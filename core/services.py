from typing import List, Dict, Any


def determine_recommended_integrations(intake_data: Dict[str, Any]) -> List[str]:
    """
    Analyze intake data and determine which integrations are recommended.
    """
    recommended = []
    
    tech = intake_data.get('technical_infrastructure', {})
    security_and_org = intake_data.get('security_and_org', {})
    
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
    
    # Check for identity provider from current compliances or other fields
    current_compliances = security_and_org.get('current_compliances', [])
    
    if tech.get('has_monitoring'):
        recommended.append('datadog')
    
    recommended.append('slack')
    
    return list(dict.fromkeys(recommended))


