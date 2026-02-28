from rest_framework import serializers
from .models import Integration, CompanyIntegration, SyncJob


class IntegrationSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    last_sync = serializers.SerializerMethodField()
    error_message = serializers.SerializerMethodField()
    is_recommended = serializers.SerializerMethodField()

    class Meta:
        model = Integration
        fields = [
            'id', 'name', 'description', 'category', 'status',
            'last_sync', 'error_message', 'required_scopes', 'is_recommended'
        ]

    def get_status(self, obj):
        company = self.context.get('company')
        if company:
            try:
                ci = CompanyIntegration.objects.get(company=company, integration=obj)
                return ci.status
            except CompanyIntegration.DoesNotExist:
                pass
        return 'not_connected'

    def get_last_sync(self, obj):
        company = self.context.get('company')
        if company:
            try:
                ci = CompanyIntegration.objects.get(company=company, integration=obj)
                return ci.last_sync
            except CompanyIntegration.DoesNotExist:
                pass
        return None

    def get_error_message(self, obj):
        company = self.context.get('company')
        if company:
            try:
                ci = CompanyIntegration.objects.get(company=company, integration=obj)
                return ci.error_message
            except CompanyIntegration.DoesNotExist:
                pass
        return None

    def get_is_recommended(self, obj):
        recommended = self.context.get('recommended_integrations', [])
        return obj.id in recommended


class IntegrationDetailSerializer(IntegrationSerializer):
    checks_count = serializers.SerializerMethodField()
    passed_checks = serializers.SerializerMethodField()
    failed_checks = serializers.SerializerMethodField()
    warning_checks = serializers.SerializerMethodField()

    class Meta(IntegrationSerializer.Meta):
        fields = IntegrationSerializer.Meta.fields + [
            'connection_config', 'checks_count', 'passed_checks',
            'failed_checks', 'warning_checks'
        ]

    def get_checks_count(self, obj):
        return obj.compliance_checks.count()

    def get_passed_checks(self, obj):
        company = self.context.get('company')
        if company:
            from compliance.models import CompanyCheckResult
            return CompanyCheckResult.objects.filter(
                company=company,
                compliance_check__integration=obj,
                status='passed'
            ).count()
        return 0

    def get_failed_checks(self, obj):
        company = self.context.get('company')
        if company:
            from compliance.models import CompanyCheckResult
            return CompanyCheckResult.objects.filter(
                company=company,
                compliance_check__integration=obj,
                status='failed'
            ).count()
        return 0

    def get_warning_checks(self, obj):
        company = self.context.get('company')
        if company:
            from compliance.models import CompanyCheckResult
            return CompanyCheckResult.objects.filter(
                company=company,
                compliance_check__integration=obj,
                status='warning'
            ).count()
        return 0


class IntegrationListResponseSerializer(serializers.Serializer):
    integrations = IntegrationSerializer(many=True)
    summary = serializers.DictField()


class ConnectRequestSerializer(serializers.Serializer):
    pass


class ConnectResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
    status = serializers.CharField()
    last_sync = serializers.DateTimeField(allow_null=True)
    message = serializers.CharField()


class DisconnectResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
    status = serializers.CharField()
    message = serializers.CharField()


class SyncResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
    sync_job_id = serializers.UUIDField()
    status = serializers.CharField()
    message = serializers.CharField()


class SyncStatusSerializer(serializers.ModelSerializer):
    integration_id = serializers.CharField(source='company_integration.integration.id')
    sync_job_id = serializers.UUIDField(source='id')

    class Meta:
        model = SyncJob
        fields = [
            'sync_job_id', 'integration_id', 'status', 'started_at',
            'completed_at', 'checks_run', 'passed', 'failed', 'warnings'
        ]
