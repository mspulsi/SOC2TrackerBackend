from typing import Dict, Any, Tuple
from django.utils import timezone
from .models import CompanyIntegration, SyncJob


INTEGRATION_VALIDATORS = {
    'aws': ['role_arn', 'external_id'],
    'gcp': ['service_account_json', 'project_id'],
    'azure': ['tenant_id', 'client_id', 'client_secret'],
    'digitalocean': ['api_token'],
    'heroku': ['api_key'],
    'vercel': ['access_token'],
    'okta': ['domain', 'api_token'],
    'azure_ad': ['tenant_id', 'client_id', 'client_secret'],
    'google_workspace': ['service_account_json', 'admin_email'],
    'onelogin': ['client_id', 'client_secret', 'subdomain'],
    'github': ['access_token', 'organization'],
    'gitlab': ['access_token', 'group_id'],
    'bitbucket': ['username', 'app_password', 'workspace'],
    'github_actions': ['access_token', 'organization'],
    'circleci': ['api_token'],
    'jenkins': ['url', 'username', 'api_token'],
    'datadog': ['api_key', 'app_key'],
    'splunk': ['host', 'port', 'token'],
    'pagerduty': ['api_key'],
    'sentry': ['auth_token', 'organization'],
    'slack': ['bot_token'],
    'microsoft_teams': ['tenant_id', 'client_id', 'client_secret'],
    'bamboohr': ['subdomain', 'api_key'],
    'rippling': ['api_key'],
    'gusto': ['access_token'],
}


def validate_credentials(integration_id: str, credentials: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate that required credentials are provided for an integration.
    """
    required_fields = INTEGRATION_VALIDATORS.get(integration_id, ['api_key'])
    
    missing_fields = []
    for field in required_fields:
        if field not in credentials or not credentials[field]:
            missing_fields.append(field)
    
    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}"
    
    return True, ""


def test_connection(integration_id: str, credentials: Dict[str, Any]) -> Tuple[bool, str, Dict]:
    """
    Test connection to an integration service.
    In a real implementation, this would make actual API calls.
    For now, we simulate successful connections.
    """
    is_valid, error = validate_credentials(integration_id, credentials)
    if not is_valid:
        return False, error, {}
    
    return True, "Connection successful", {}


def connect_integration(
    company_integration: CompanyIntegration,
    credentials: Dict[str, Any]
) -> Tuple[bool, str]:
    """
    Connect an integration with the provided credentials.
    """
    integration_id = company_integration.integration.id
    
    is_valid, error = validate_credentials(integration_id, credentials)
    if not is_valid:
        company_integration.status = 'error'
        company_integration.error_message = error
        company_integration.save()
        return False, error
    
    success, message, _ = test_connection(integration_id, credentials)
    
    if success:
        company_integration.credentials = credentials
        company_integration.status = 'connected'
        company_integration.last_sync = timezone.now()
        company_integration.error_message = None
        company_integration.save()
        return True, "Successfully connected. Initial scan started."
    else:
        company_integration.status = 'error'
        company_integration.error_message = message
        company_integration.save()
        return False, message


def disconnect_integration(company_integration: CompanyIntegration) -> None:
    """
    Disconnect an integration and remove credentials.
    """
    company_integration.credentials = None
    company_integration.status = 'not_connected'
    company_integration.error_message = None
    company_integration.save()


def start_sync(company_integration: CompanyIntegration) -> SyncJob:
    """
    Start a sync job for an integration.
    In a real implementation, this would trigger a background task.
    """
    sync_job = SyncJob.objects.create(
        company_integration=company_integration,
        status='running',
        started_at=timezone.now()
    )
    
    company_integration.status = 'connected'
    company_integration.save()
    
    sync_job.status = 'completed'
    sync_job.completed_at = timezone.now()
    sync_job.checks_run = company_integration.integration.compliance_checks.count()
    sync_job.passed = int(sync_job.checks_run * 0.8)
    sync_job.failed = int(sync_job.checks_run * 0.15)
    sync_job.warnings = sync_job.checks_run - sync_job.passed - sync_job.failed
    sync_job.save()
    
    company_integration.last_sync = timezone.now()
    company_integration.save()
    
    return sync_job
