import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    email = models.EmailField(unique=True)
    company = models.ForeignKey(
        'Company',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='users'
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email


class Company(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Companies'

    def __str__(self):
        return self.name


class IntakeData(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name='intake_data'
    )
    company_info = models.JSONField(default=dict)
    technical_infrastructure = models.JSONField(default=dict)
    data_handling = models.JSONField(default=dict)
    security_posture = models.JSONField(default=dict)
    access_control = models.JSONField(default=dict)
    vendor_management = models.JSONField(default=dict)
    business_continuity = models.JSONField(default=dict)
    recommended_integrations = models.JSONField(default=list)
    soc2_type = models.CharField(max_length=10, default='type1')
    trust_service_criteria = models.JSONField(default=list)
    target_completion_date = models.DateField(null=True, blank=True)
    estimated_sprints = models.IntegerField(null=True, blank=True)
    estimated_controls = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Intake Data'
        verbose_name_plural = 'Intake Data'

    def __str__(self):
        return f"Intake for {self.company.name}"
