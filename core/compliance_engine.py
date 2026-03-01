"""
SOC 2 Compliance Engine

Generates a compliance roadmap from intake data including:
- Trust Service Criteria determination
- Maturity score calculation
- Timeline estimation
- Gap analysis
- Required policies
- Evidence requirements
- Risk assessment
- Sprint plan
- Scope decision
"""

from datetime import datetime
from typing import Dict, Any, List, Tuple


class IntakeAccessor:
    """Helper class to access intake data with dot notation and safe defaults."""
    
    def __init__(self, data: Dict[str, Any]):
        self._data = data
    
    @property
    def company_info(self):
        return _DictAccessor(self._data.get('company_info', {}))
    
    @property
    def technical_infrastructure(self):
        return _DictAccessor(self._data.get('technical_infrastructure', {}))
    
    @property
    def data_handling(self):
        return _DictAccessor(self._data.get('data_handling', {}))
    
    @property
    def security_and_org(self):
        return _DictAccessor(self._data.get('security_and_org', {}))
    
    @property
    def vendor_management(self):
        return _DictAccessor(self._data.get('vendor_management', {}))
    
    @property
    def target_completion_date(self):
        return self._data.get('target_completion_date')
    
    @property
    def soc2_type(self):
        return self._data.get('soc2_type', 'type1')


class _DictAccessor:
    """Helper to access dict values as attributes."""
    
    def __init__(self, data: Dict[str, Any]):
        self._data = data
    
    def __getattr__(self, name):
        value = self._data.get(name)
        if value is None:
            if name.startswith('has_') or name.startswith('uses_') or name.startswith('handles_'):
                return False
            if name.endswith('_count') or name.endswith('s'):
                return []
            return ''
        return value


def determine_trust_service_criteria(intake: IntakeAccessor) -> List[str]:
    """
    Auto-determine which of the 5 Trust Service Criteria apply based on intake data.
    """
    criteria = ["security"]  # Always required
    
    data_residency = intake.data_handling.data_residency_requirements or []
    
    # Privacy: if handling PII, PHI, or GDPR applies
    if (intake.data_handling.handles_customer_pii or
        intake.data_handling.handles_phi or
        "European Union (GDPR)" in data_residency):
        criteria.append("privacy")
    
    # Confidentiality: if handling PHI, payment data, or has data residency requirements
    if (intake.data_handling.handles_phi or
        intake.data_handling.handles_payment_data or
        len(data_residency) > 0):
        criteria.append("confidentiality")
    
    # Availability: if has production databases or uses containers (implies SLA commitments)
    if (intake.technical_infrastructure.has_production_database or
        intake.technical_infrastructure.uses_containers):
        criteria.append("availability")
    
    # Processing Integrity: if handling payment data (accuracy matters)
    if intake.data_handling.handles_payment_data:
        criteria.append("processing_integrity")
    
    return criteria


def calculate_maturity_score(intake: IntakeAccessor) -> Tuple[int, List[Dict]]:
    """
    Calculate a 0-100 score based on existing security controls.
    Returns (score, breakdown) where breakdown shows points per category.
    """
    current_compliances = intake.security_and_org.current_compliances or []
    
    # Helper to check if they have existing compliances
    has_compliances = (
        len(current_compliances) > 0 and
        "None" not in current_compliances
    )
    
    # Helper to check security ownership
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    
    breakdown = [
        {
            "category": "Security & Organization",
            "maximum": 40,
            "earned": 0,
            "controls": [
                {
                    "name": "Security Ownership",
                    "maximum": 20,
                    "earned": 20 if has_security_owner else 0
                },
                {
                    "name": "Existing Compliance",
                    "maximum": 20,
                    "earned": 20 if has_compliances else 0
                }
            ]
        },
        {
            "category": "Technical Infrastructure",
            "maximum": 30,
            "earned": 0,
            "controls": [
                {
                    "name": "CI/CD Pipeline",
                    "maximum": 15,
                    "earned": 15 if intake.technical_infrastructure.has_ci_cd else 0
                },
                {
                    "name": "Source Code Management",
                    "maximum": 15,
                    "earned": 15 if intake.technical_infrastructure.source_code_management else 0
                }
            ]
        },
        {
            "category": "Vendor Management",
            "maximum": 30,
            "earned": 0,
            "controls": [
                {
                    "name": "Vendor Risk Assessment",
                    "maximum": 12,
                    "earned": 12 if intake.vendor_management.has_vendor_assessment else 0
                },
                {
                    "name": "Data Processing Agreements",
                    "maximum": 9,
                    "earned": 9 if intake.vendor_management.has_data_processing_agreements else 0
                },
                {
                    "name": "Vendor Inventory",
                    "maximum": 9,
                    "earned": 9 if intake.vendor_management.has_vendor_inventory else 0
                }
            ]
        }
    ]
    
    # Sum earned per category
    for category in breakdown:
        category["earned"] = sum(c["earned"] for c in category["controls"])
    
    # Total score (capped at 100)
    score = min(sum(cat["earned"] for cat in breakdown), 100)
    
    return score, breakdown


def score_to_risk_level(score: int) -> str:
    """Convert maturity score to risk level."""
    if score < 30:
        return "critical"
    elif score < 50:
        return "high"
    elif score < 70:
        return "medium"
    else:
        return "low"


def calculate_timeline(intake: IntakeAccessor, maturity_score: int, trust_service_criteria: List[str]) -> int:
    """
    Returns estimated weeks to be audit-ready.
    """
    # Base timeline by SOC 2 type
    if intake.soc2_type == "type1":
        weeks = 8
    else:  # type2
        weeks = 20
    
    # Maturity modifier
    if maturity_score < 30:
        weeks += 8
    elif maturity_score < 50:
        weeks += 4
    elif maturity_score >= 70:
        weeks -= 4
    
    # Sensitive data adds audit scope
    if intake.data_handling.handles_phi or intake.data_handling.handles_payment_data:
        weeks += 4
    
    # Extra trust criteria beyond Security (each adds complexity)
    extra_criteria = len([c for c in trust_service_criteria if c != "security"])
    weeks += extra_criteria * 2
    
    # Organizational factors
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    if not has_security_owner:
        weeks += 4
    
    employee_count = intake.company_info.employee_count
    if employee_count == "50+":
        weeks += 2
    
    # Contractors add complexity
    if intake.security_and_org.uses_contractors:
        weeks += 2
    
    # Minimum timeline
    min_weeks = 6 if intake.soc2_type == "type1" else 12
    return max(weeks, min_weeks)


def build_gaps(intake: IntakeAccessor, trust_service_criteria: List[str]) -> List[Dict]:
    """
    Identify compliance gaps based on current state.
    """
    gaps = []
    
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    
    # CC8.1 – Change Management
    if not intake.technical_infrastructure.has_ci_cd:
        gaps.append({
            "control": "CC8.1 – Change Management",
            "current_state": "No formal CI/CD or change management process",
            "required_state": "All production changes go through documented, approved pipeline",
            "severity": "medium"
        })
    
    # CC1.x – Control Environment (Security Ownership)
    if not has_security_owner:
        gaps.append({
            "control": "CC1.x – Control Environment",
            "current_state": "No designated security owner",
            "required_state": "A named individual responsible for security oversight",
            "severity": "high"
        })
    
    # CC6.x – Third-Party Access (Contractors)
    if intake.security_and_org.uses_contractors:
        gaps.append({
            "control": "CC6.x – Third-Party Access",
            "current_state": "Contractors have system access",
            "required_state": "Contractor access documented, reviewed quarterly, and terminated promptly when engagement ends",
            "severity": "medium"
        })
    
    # P1.x – Privacy (if Privacy criteria applies)
    if "privacy" in trust_service_criteria and intake.data_handling.handles_customer_pii:
        gaps.append({
            "control": "P1.x – Privacy",
            "current_state": "Handling customer PII without documented privacy controls",
            "required_state": "Data classified by sensitivity; privacy notice published; consent mechanisms in place",
            "severity": "high"
        })
    
    # CC9.2 – Vendor Risk
    vendor_count = intake.vendor_management.critical_vendor_count
    if (not intake.vendor_management.has_vendor_assessment and
        vendor_count != "0-5"):
        gaps.append({
            "control": "CC9.2 – Vendor Risk",
            "current_state": "No vendor security assessments performed",
            "required_state": "Critical vendors assessed annually; risk ratings documented",
            "severity": "medium"
        })
    
    return gaps


def build_policies(intake: IntakeAccessor) -> List[Dict]:
    """
    Determine which policies are needed and which likely exist.
    """
    current_compliances = intake.security_and_org.current_compliances or []
    has_compliances = (
        len(current_compliances) > 0 and
        "None" not in current_compliances
    )
    
    # Base required policies
    policies = [
        {"id": "isp", "name": "Information Security Policy", "exists": has_compliances, "required": True, "conditional": None},
        {"id": "acp", "name": "Access Control Policy", "exists": has_compliances, "required": True, "conditional": None},
        {"id": "irp", "name": "Incident Response Policy", "exists": False, "required": True, "conditional": None},
        {"id": "cmp", "name": "Change Management Policy", "exists": intake.technical_infrastructure.has_ci_cd, "required": True, "conditional": None},
        {"id": "vmp", "name": "Vendor Management Policy", "exists": intake.vendor_management.has_vendor_assessment, "required": True, "conditional": None},
        {"id": "rap", "name": "Risk Assessment Policy", "exists": has_compliances, "required": True, "conditional": None},
        {"id": "bcp", "name": "Business Continuity & Disaster Recovery Policy", "exists": False, "required": True, "conditional": None},
        {"id": "dcp", "name": "Data Classification Policy", "exists": False, "required": True, "conditional": None},
        {"id": "aup", "name": "Acceptable Use Policy", "exists": has_compliances, "required": True, "conditional": None},
        {"id": "pap", "name": "Password & Authentication Policy", "exists": False, "required": True, "conditional": None},
    ]
    
    # Conditional policies based on data types
    if intake.data_handling.handles_phi:
        policies.append({
            "id": "hipaa",
            "name": "HIPAA-Aligned Data Handling Policy",
            "exists": False,
            "required": True,
            "conditional": "Required because you handle Protected Health Information (PHI)"
        })
    
    if intake.data_handling.handles_payment_data:
        policies.append({
            "id": "pci",
            "name": "Cardholder Data Security Policy",
            "exists": False,
            "required": True,
            "conditional": "Required because you handle payment card data"
        })
    
    data_residency = intake.data_handling.data_residency_requirements or []
    has_eu = "European Union (GDPR)" in data_residency
    if has_eu or intake.data_handling.handles_customer_pii:
        policies.append({
            "id": "gdpr",
            "name": "Data Subject Rights & Privacy Policy",
            "exists": False,
            "required": True,
            "conditional": "Required because you operate in the EU (GDPR)" if has_eu else "Required because you handle customer PII"
        })
    
    # Contractor policy
    if intake.security_and_org.uses_contractors:
        policies.append({
            "id": "contractor",
            "name": "Third-Party/Contractor Access Policy",
            "exists": False,
            "required": True,
            "conditional": "Required because you use contractors or external developers"
        })
    
    return policies


def build_evidence(intake: IntakeAccessor) -> List[Dict]:
    """
    Determine what evidence needs to be collected for the audit.
    """
    is_type2 = intake.soc2_type == "type2"
    clouds = intake.technical_infrastructure.cloud_providers or []
    scm = intake.technical_infrastructure.source_code_management
    
    current_compliances = intake.security_and_org.current_compliances or []
    has_compliances = (
        len(current_compliances) > 0 and
        "None" not in current_compliances
    )
    
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    
    # Determine cloud-specific log source
    if "AWS" in clouds:
        log_source = "AWS CloudTrail and CloudWatch"
    elif "Google Cloud (GCP)" in clouds:
        log_source = "GCP Cloud Audit Logs and Cloud Logging"
    elif "Microsoft Azure" in clouds:
        log_source = "Azure Monitor and Activity Log"
    else:
        log_source = "your cloud provider's logging console"
    
    # SCM-specific change management source
    if scm == "GitHub":
        change_source = "GitHub pull request history and branch protection settings"
    elif scm == "GitLab":
        change_source = "GitLab merge request history and protected branches"
    elif scm == "Bitbucket":
        change_source = "Bitbucket pull request history"
    else:
        change_source = "your version control system"
    
    evidence = [
        {
            "id": "access-list",
            "name": "User Access List with Roles",
            "description": "Complete list of all users with their roles and access levels to production systems",
            "collection_method": "Export user list from your identity provider or each system; document roles in a spreadsheet",
            "days_required": 0,
            "already_have": False,
            "category": "access"
        },
        {
            "id": "policies-signed",
            "name": "Signed Security Policies",
            "description": "All required security policies signed/approved by management",
            "collection_method": "Export signed policy documents from your document management system or HR platform",
            "days_required": 0,
            "already_have": has_compliances,
            "category": "policy"
        },
        {
            "id": "vendor-inventory",
            "name": "Vendor Inventory & Risk Ratings",
            "description": "List of all critical vendors with their security posture and risk rating",
            "collection_method": "Export vendor list from your GRC tool, or compile from contract records; include SOC 2 reports for critical vendors",
            "days_required": 0,
            "already_have": intake.vendor_management.has_vendor_inventory and intake.vendor_management.has_vendor_assessment,
            "category": "vendor"
        },
        {
            "id": "security-owner",
            "name": "Security Responsibility Documentation",
            "description": "Documentation showing who is responsible for security at the organization",
            "collection_method": "Org chart or job description showing security responsibilities",
            "days_required": 0,
            "already_have": has_security_owner,
            "category": "policy"
        }
    ]
    
    # Type 2 requires rolling evidence over the audit period (90 days)
    if is_type2:
        evidence.extend([
            {
                "id": "access-logs",
                "name": "90-Day Access & Authentication Logs",
                "description": "Logs showing who accessed what systems and when over the audit period",
                "collection_method": f"Export authentication logs from {log_source}; filter for production system access",
                "days_required": 90,
                "already_have": False,
                "category": "access"
            },
            {
                "id": "change-records",
                "name": "90-Day Change Management Records",
                "description": "All production changes with approvals over the audit period",
                "collection_method": f"Export from {change_source}; auditors look for approved PRs/MRs before merges",
                "days_required": 90,
                "already_have": intake.technical_infrastructure.has_ci_cd,
                "category": "change"
            },
            {
                "id": "access-reviews",
                "name": "Quarterly Access Review Evidence",
                "description": "Documentation that user access was reviewed and certified",
                "collection_method": "Export access review completion records; screenshot approvals or certification emails",
                "days_required": 90,
                "already_have": False,
                "category": "access"
            }
        ])
    
    return evidence


def build_risks(intake: IntakeAccessor) -> List[Dict]:
    """
    Identify top risks based on intake data.
    """
    risks = []
    
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    
    # Risk: No security owner
    if not has_security_owner:
        risks.append({
            "id": "risk-ownership",
            "title": "No Designated Security Owner",
            "description": "Without a named security owner, there is no accountability for security decisions and no one for auditors to interview about your security program.",
            "severity": "high",
            "remediation": "Designate a security owner immediately. This can be a part-time responsibility for the CTO or engineering lead.",
            "sprint_reference": 1
        })
    
    # Risk: Contractor access
    if intake.security_and_org.uses_contractors:
        risks.append({
            "id": "risk-contractors",
            "title": "Contractor Access Requires Documentation",
            "description": "External developers have access to your systems. Auditors will ask how you manage and review their access.",
            "severity": "medium",
            "remediation": "Document all contractor access. Implement quarterly access reviews. Ensure contractor access is terminated within 24 hours of engagement end.",
            "sprint_reference": 2
        })
    
    # Risk: Unassessed vendors
    vendor_count = intake.vendor_management.critical_vendor_count
    many_vendors = vendor_count in ["16-30", "31-50", "50+"]
    if not intake.vendor_management.has_vendor_assessment and many_vendors:
        risks.append({
            "id": "risk-vendors",
            "title": "Unassessed Third-Party Risk",
            "description": f"You have {vendor_count} vendors with no formal security assessments. Auditors treat your vendors as extensions of your security boundary.",
            "severity": "medium",
            "remediation": "Prioritize your top 10 critical vendors. Request their SOC 2 reports. For others, use a vendor security questionnaire.",
            "sprint_reference": 3
        })
    
    # Risk: PHI handling
    if intake.data_handling.handles_phi:
        risks.append({
            "id": "risk-phi",
            "title": "PHI Handling Requires Additional Controls",
            "description": "Protected Health Information requires HIPAA-aligned controls beyond standard SOC 2 requirements.",
            "severity": "high",
            "remediation": "Ensure encryption at rest and in transit. Implement audit logging for all PHI access. Consider HIPAA compliance alongside SOC 2.",
            "sprint_reference": 1
        })
    
    # Risk: Payment data
    if intake.data_handling.handles_payment_data:
        risks.append({
            "id": "risk-pci",
            "title": "Payment Data Handling Requires PCI Considerations",
            "description": "Handling payment card data may require PCI DSS compliance in addition to SOC 2.",
            "severity": "high",
            "remediation": "Evaluate PCI DSS scope. Consider using a payment processor to reduce scope. Ensure proper tokenization and encryption.",
            "sprint_reference": 1
        })
    
    # Sort by severity and return top 5
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    risks.sort(key=lambda r: severity_order.get(r["severity"], 99))
    return risks[:5]


def build_sprints(intake: IntakeAccessor, policies: List[Dict], total_weeks: int) -> List[Dict]:
    """
    Generate 2-week sprints with tasks based on gaps and requirements.
    """
    sprints = []
    clouds = intake.technical_infrastructure.cloud_providers or []
    scm = intake.technical_infrastructure.source_code_management or "your source control system"
    
    security_responsible = intake.security_and_org.security_responsible
    has_security_owner = (
        security_responsible and
        security_responsible != "No one assigned yet"
    )
    
    # ─── Sprint 1: Foundation & Critical Controls ───────────────────────────
    sprint1_tasks = []
    
    if not has_security_owner:
        sprint1_tasks.append({
            "id": "s1-owner",
            "title": "Designate Security Owner",
            "description": "Assign a named individual responsible for security oversight. Document their responsibilities and authority.",
            "category": "process",
            "priority": "critical",
            "effort": "hours",
            "control_reference": "CC1.1",
            "completed": False,
            "why": "Auditors need someone to interview about your security program. This is a blocker."
        })
    
    sprint1_tasks.append({
        "id": "s1-policies",
        "title": "Draft Core Security Policies",
        "description": "Create Information Security Policy, Access Control Policy, and Incident Response Policy. These are the foundation for all other compliance work.",
        "category": "policy",
        "priority": "critical",
        "effort": "days",
        "control_reference": "CC1.x",
        "completed": False,
        "why": "Policies are the first documents auditors request. Everything else is built on them."
    })
    
    sprints.append({
        "number": 1,
        "name": "Foundation & Critical Controls",
        "weeks": "Weeks 1–2",
        "focus": "Address critical gaps that block all other compliance work",
        "tasks": sprint1_tasks
    })
    
    # ─── Sprint 2: Access Controls & Documentation ──────────────────────────
    sprint2_tasks = []
    
    if intake.security_and_org.uses_contractors:
        sprint2_tasks.append({
            "id": "s2-contractor",
            "title": "Document Contractor Access Controls",
            "description": "Create a contractor access policy. Document all current contractor access. Establish offboarding procedures for when engagements end.",
            "category": "process",
            "priority": "high",
            "effort": "days",
            "control_reference": "CC6.x",
            "completed": False,
            "why": "You use external developers. Auditors will specifically ask how you manage their access."
        })
    
    sprint2_tasks.append({
        "id": "s2-access-review",
        "title": "Run First Formal Access Review",
        "description": "Pull the current user list for all production systems. Have each manager certify their team's access is appropriate. Remove any stale or excess access. Document the review.",
        "category": "process",
        "priority": "high",
        "effort": "days",
        "control_reference": "CC6.3",
        "completed": False,
        "why": "Access reviews are often where you find accounts from ex-employees or contractors that should have been removed."
    })
    
    sprints.append({
        "number": 2,
        "name": "Access Controls & Documentation",
        "weeks": "Weeks 3–4",
        "focus": "Formalize access management and security documentation",
        "tasks": sprint2_tasks
    })
    
    # ─── Sprint 3: Policies & Vendor Risk ───────────────────────────────────
    sprint3_tasks = []
    
    missing_policies = [p for p in policies if not p["exists"] and p["required"]]
    if missing_policies:
        policy_names = ", ".join(p["name"] for p in missing_policies)
        sprint3_tasks.append({
            "id": "s3-policies",
            "title": f"Write Remaining {len(missing_policies)} Required Policies",
            "description": f"Complete: {policy_names}. Each policy should be reviewed and approved by management before the audit window opens.",
            "category": "policy",
            "priority": "high",
            "effort": "weeks",
            "control_reference": "CC1.x",
            "completed": False,
            "why": "Auditors will request all policies during fieldwork. Missing policies are automatic findings — they cannot be remediated during the audit."
        })
    
    if not intake.vendor_management.has_vendor_assessment:
        vendor_count = intake.vendor_management.critical_vendor_count or "your"
        sprint3_tasks.append({
            "id": "s3-vendors",
            "title": "Assess Critical Vendors",
            "description": f"Identify your top {vendor_count} critical vendors. Request SOC 2 Type 2 reports from the top 5. For the rest, send a vendor security questionnaire. Document risk ratings.",
            "category": "process",
            "priority": "medium",
            "effort": "weeks",
            "control_reference": "CC9.2",
            "completed": False,
            "why": "If a critical vendor is breached and you cannot show due diligence, it reflects on your audit."
        })
    
    if sprint3_tasks:
        sprints.append({
            "number": 3,
            "name": "Policies & Vendor Risk",
            "weeks": "Weeks 5–6",
            "focus": "Complete policy library and third-party risk program",
            "tasks": sprint3_tasks
        })
    
    # ─── Sprint 4: Technical Controls & Monitoring ──────────────────────────
    sprint4_tasks = []
    
    if not intake.technical_infrastructure.has_ci_cd:
        sprint4_tasks.append({
            "id": "s4-cicd",
            "title": f"Formalize Change Management in {scm}",
            "description": "Require pull request approvals before merging to main. Enable branch protection rules. Document your deployment process. This creates an automatic audit trail.",
            "category": "technical",
            "priority": "medium",
            "effort": "hours",
            "control_reference": "CC8.1",
            "completed": False,
            "why": "Auditors need to see that you review every production change. Branch protection rules enforce this automatically."
        })
    
    # Logging task with cloud-specific instructions
    if "AWS" in clouds:
        logging_desc = "Enable AWS CloudTrail in all regions, configure CloudWatch log groups, set retention to 365 days, and create alerts for root account usage and failed logins."
    elif "Google Cloud (GCP)" in clouds:
        logging_desc = "Enable Cloud Audit Logs for all services, configure log sinks to Cloud Storage, set up Cloud Monitoring alerts for admin activity."
    else:
        logging_desc = "Enable audit logging in all production systems; aggregate into a central location with 365-day retention."
    
    sprint4_tasks.append({
        "id": "s4-logging",
        "title": "Enable Centralized Logging & Alerting",
        "description": logging_desc,
        "category": "technical",
        "priority": "critical" if intake.soc2_type == "type2" else "high",
        "effort": "days",
        "control_reference": "CC7.2",
        "completed": False,
        "why": "For Type 2 audit, every day without logging is a day you can't count toward your 90-day evidence period." if intake.soc2_type == "type2" else "Auditors need to see that you can detect and respond to security events."
    })
    
    if sprint4_tasks:
        sprints.append({
            "number": 4,
            "name": "Technical Controls & Monitoring",
            "weeks": "Weeks 7–8",
            "focus": "Implement technical controls and monitoring",
            "tasks": sprint4_tasks
        })
    
    # ─── Final Sprint: Evidence Collection & Audit Prep ─────────────────────
    total_sprints = len(sprints) + 1
    last_week_start = total_sprints * 2 - 1
    last_week_end = total_weeks
    
    sprints.append({
        "number": total_sprints,
        "name": "Evidence Collection & Audit Prep",
        "weeks": f"Weeks {last_week_start}–{last_week_end}",
        "focus": "Gather all evidence artifacts and prepare for auditor fieldwork",
        "tasks": [
            {
                "id": "se-evidence",
                "title": "Compile Evidence Package",
                "description": "Collect all required evidence artifacts. Organize by control area. For Type 2, ensure log exports cover the full audit period. Name files consistently for auditor handoff.",
                "category": "evidence",
                "priority": "critical",
                "effort": "weeks",
                "control_reference": "All",
                "completed": False,
                "why": "Auditors will request evidence within 48 hours of starting fieldwork. An organized package demonstrates maturity."
            },
            {
                "id": "se-auditor",
                "title": "Select and Engage Auditor",
                "description": "Issue RFP to 2-3 AICPA-licensed CPA firms specializing in SOC 2. Budget $15,000–$40,000 for Type 1 or $30,000–$80,000 for Type 2. Timeline from engagement to report is 6-12 weeks.",
                "category": "process",
                "priority": "high",
                "effort": "weeks",
                "control_reference": "N/A",
                "completed": False,
                "why": "Starting auditor selection late is the #1 reason companies miss target dates. Book now, even before evidence is fully ready."
            },
            {
                "id": "se-preaudit",
                "title": "Run Internal Pre-Audit Review",
                "description": "Walk through each control area and verify evidence exists. Identify any gaps. Create remediation tickets for anything missing. Better to find gaps now than during fieldwork.",
                "category": "process",
                "priority": "high",
                "effort": "days",
                "control_reference": "All",
                "completed": False,
                "why": "Findings discovered during the pre-audit can be fixed before the real audit. Findings discovered during fieldwork become report findings."
            }
        ]
    })
    
    return sprints


def build_scope(intake: IntakeAccessor, trust_service_criteria: List[str]) -> Dict:
    """
    Generate the audit scope summary.
    """
    clouds = intake.technical_infrastructure.cloud_providers or []
    scm = intake.technical_infrastructure.source_code_management
    
    # Systems in scope
    systems = []
    if clouds:
        systems.extend(clouds)
    if scm:
        systems.append(scm)
    
    if not systems:
        systems = ["All production systems"]
    
    # Build justification
    employee_count = intake.company_info.employee_count or "small"
    industry = intake.company_info.industry or "technology"
    
    justification_parts = [
        f"A {employee_count}-person {industry} company."
    ]
    
    if intake.data_handling.handles_phi:
        justification_parts.append("PHI handling requires Privacy and Confidentiality criteria coverage.")
    if intake.data_handling.handles_payment_data:
        justification_parts.append("Payment data handling adds PCI DSS considerations alongside SOC 2 controls.")
    if intake.data_handling.handles_customer_pii and "privacy" in trust_service_criteria:
        justification_parts.append("Customer PII processing supports the Privacy criteria inclusion.")
    
    # Audit cost estimate
    audit_cost = "$15,000–$40,000" if intake.soc2_type == "type1" else "$30,000–$80,000"
    
    return {
        "type": intake.soc2_type,
        "criteria": trust_service_criteria,
        "justification": " ".join(justification_parts),
        "systems_in_scope": systems,
        "estimated_audit_cost": audit_cost
    }


def generate_roadmap(intake_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main entry point. Takes intake data, returns complete compliance roadmap.
    """
    intake = IntakeAccessor(intake_data)
    
    # Step 1: Auto-determine trust service criteria
    trust_service_criteria = determine_trust_service_criteria(intake)
    
    # Step 2: Calculate maturity score
    maturity_score, score_breakdown = calculate_maturity_score(intake)
    risk_level = score_to_risk_level(maturity_score)
    
    # Step 3: Calculate timeline
    recommended_timeline = calculate_timeline(intake, maturity_score, trust_service_criteria)
    
    # Step 4: Build all components
    gaps = build_gaps(intake, trust_service_criteria)
    policies = build_policies(intake)
    evidence = build_evidence(intake)
    risks = build_risks(intake)
    sprints = build_sprints(intake, policies, recommended_timeline)
    scope = build_scope(intake, trust_service_criteria)
    
    return {
        "maturity_score": maturity_score,
        "risk_level": risk_level,
        "recommended_timeline": recommended_timeline,
        "trust_service_criteria": trust_service_criteria,
        "sprints": sprints,
        "gaps": gaps,
        "policies": policies,
        "evidence": evidence,
        "risks": risks,
        "scope": scope,
        "score_breakdown": score_breakdown,
        "generated_at": datetime.utcnow().isoformat() + "Z"
    }
