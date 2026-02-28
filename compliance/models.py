import uuid
from django.db import models
from django.conf import settings


CHECK_STATUS = [
    ('pending', 'Pending'),
    ('running', 'Running'),
    ('passed', 'Passed'),
    ('failed', 'Failed'),
    ('warning', 'Warning'),
    ('not_applicable', 'Not Applicable'),
    ('acknowledged', 'Acknowledged'),
]


class ComplianceCheck(models.Model):
    id = models.CharField(max_length=100, primary_key=True)
    integration = models.ForeignKey(
        'integrations.Integration',
        on_delete=models.CASCADE,
        related_name='compliance_checks'
    )
    name = models.CharField(max_length=200)
    description = models.TextField()
    control_ids = models.JSONField(default=list)
    check_function = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.id}: {self.name}"


class CompanyCheckResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        'core.Company',
        on_delete=models.CASCADE,
        related_name='check_results'
    )
    compliance_check = models.ForeignKey(
        ComplianceCheck,
        on_delete=models.CASCADE,
        related_name='results'
    )
    status = models.CharField(max_length=20, choices=CHECK_STATUS, default='pending')
    result = models.JSONField(null=True, blank=True)
    last_run = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='acknowledged_checks'
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_until = models.DateField(null=True, blank=True)
    acknowledgment_reason = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['company', 'compliance_check']

    def __str__(self):
        return f"{self.company.name} - {self.compliance_check.id}: {self.status}"
