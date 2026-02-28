import uuid
from django.db import models
from django.conf import settings
from cryptography.fernet import Fernet
import json


INTEGRATION_CATEGORIES = [
    ('cloud_provider', 'Cloud Provider'),
    ('identity_provider', 'Identity Provider'),
    ('source_control', 'Source Control'),
    ('ci_cd', 'CI/CD'),
    ('monitoring', 'Monitoring'),
    ('database', 'Database'),
    ('communication', 'Communication'),
    ('hr_system', 'HR System'),
]

INTEGRATION_STATUS = [
    ('not_connected', 'Not Connected'),
    ('connecting', 'Connecting'),
    ('connected', 'Connected'),
    ('error', 'Error'),
]


class Integration(models.Model):
    id = models.CharField(max_length=50, primary_key=True)
    name = models.CharField(max_length=100)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=INTEGRATION_CATEGORIES)
    required_scopes = models.JSONField(default=list)
    connection_config = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class CompanyIntegration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        'core.Company',
        on_delete=models.CASCADE,
        related_name='integrations'
    )
    integration = models.ForeignKey(
        Integration,
        on_delete=models.CASCADE,
        related_name='company_integrations'
    )
    status = models.CharField(
        max_length=20,
        choices=INTEGRATION_STATUS,
        default='not_connected'
    )
    _credentials = models.TextField(null=True, blank=True, db_column='credentials')
    last_sync = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['company', 'integration']

    def __str__(self):
        return f"{self.company.name} - {self.integration.name}"

    @property
    def credentials(self):
        if not self._credentials:
            return None
        try:
            key = settings.CREDENTIALS_ENCRYPTION_KEY
            if not key:
                return json.loads(self._credentials)
            f = Fernet(key.encode())
            decrypted = f.decrypt(self._credentials.encode())
            return json.loads(decrypted.decode())
        except Exception:
            return None

    @credentials.setter
    def credentials(self, value):
        if value is None:
            self._credentials = None
            return
        try:
            key = settings.CREDENTIALS_ENCRYPTION_KEY
            json_data = json.dumps(value)
            if not key:
                self._credentials = json_data
            else:
                f = Fernet(key.encode())
                encrypted = f.encrypt(json_data.encode())
                self._credentials = encrypted.decode()
        except Exception:
            self._credentials = json.dumps(value)


class SyncJob(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_integration = models.ForeignKey(
        CompanyIntegration,
        on_delete=models.CASCADE,
        related_name='sync_jobs'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    checks_run = models.IntegerField(default=0)
    passed = models.IntegerField(default=0)
    failed = models.IntegerField(default=0)
    warnings = models.IntegerField(default=0)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sync {self.id} - {self.company_integration}"
