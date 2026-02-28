from typing import List, Dict, Any


def determine_recommended_integrations(intake_data: Dict[str, Any]) -> List[str]:
    """
    Analyze intake data and determine which integrations are recommended.
    """
    recommended = []
    
    tech = intake_data.get('technical_infrastructure', {})
    access = intake_data.get('access_control', {})
    
    cloud_providers = tech.get('cloud_providers', [])
    cloud_mapping = {
        'AWS': 'aws',
        'Amazon Web Services': 'aws',
        'Google Cloud (GCP)': 'gcp',
        'GCP': 'gcp',
        'Google Cloud': 'gcp',
        'Microsoft Azure': 'azure',
        'Azure': 'azure',
        'DigitalOcean': 'digitalocean',
        'Heroku': 'heroku',
        'Vercel': 'vercel',
    }
    
    for provider in cloud_providers:
        if provider in cloud_mapping:
            recommended.append(cloud_mapping[provider])
    
    scm = tech.get('source_code_management', '')
    scm_mapping = {
        'GitHub': 'github',
        'GitLab': 'gitlab',
        'Bitbucket': 'bitbucket',
    }
    if scm in scm_mapping:
        recommended.append(scm_mapping[scm])
    
    if tech.get('has_ci_cd'):
        if 'github' in recommended:
            recommended.append('github_actions')
        elif 'gitlab' in recommended:
            pass  # GitLab CI is included with GitLab
        else:
            recommended.append('circleci')
    
    sso_provider = access.get('sso_provider', '')
    sso_mapping = {
        'Okta': 'okta',
        'Azure AD': 'azure_ad',
        'Google Workspace': 'google_workspace',
        'OneLogin': 'onelogin',
    }
    if sso_provider in sso_mapping:
        recommended.append(sso_mapping[sso_provider])
    
    if tech.get('has_monitoring'):
        recommended.append('datadog')
    
    recommended.append('slack')
    
    return list(dict.fromkeys(recommended))


def estimate_compliance_effort(intake_data: Dict[str, Any]) -> Dict[str, int]:
    """
    Estimate the number of sprints and controls based on intake data.
    """
    base_controls = 50
    additional_controls = 0
    
    tech = intake_data.get('technical_infrastructure', {})
    security = intake_data.get('security_posture', {})
    data = intake_data.get('data_handling', {})
    
    cloud_providers = tech.get('cloud_providers', [])
    additional_controls += len(cloud_providers) * 10
    
    if data.get('handles_customer_pii'):
        additional_controls += 15
    if data.get('handles_phi'):
        additional_controls += 20
    if data.get('handles_payment_data'):
        additional_controls += 15
    
    if not security.get('has_security_policies'):
        additional_controls += 10
    if not security.get('has_incident_response_plan'):
        additional_controls += 5
    if not security.get('has_vulnerability_management'):
        additional_controls += 8
    
    total_controls = base_controls + additional_controls
    
    controls_per_sprint = 12
    estimated_sprints = max(4, (total_controls + controls_per_sprint - 1) // controls_per_sprint)
    
    return {
        'estimated_controls': total_controls,
        'estimated_sprints': estimated_sprints,
    }
