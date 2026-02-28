from rest_framework import serializers
from .models import ComplianceCheck, CompanyCheckResult


class CheckResultSerializer(serializers.Serializer):
    passed = serializers.BooleanField()
    message = serializers.CharField()
    details = serializers.CharField(allow_null=True, required=False)
    resources_checked = serializers.IntegerField(required=False)
    resources_passed = serializers.IntegerField(required=False)
    remediation = serializers.CharField(allow_null=True, required=False)


class ComplianceCheckSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    last_run = serializers.SerializerMethodField()
    result = serializers.SerializerMethodField()

    class Meta:
        model = ComplianceCheck
        fields = ['id', 'name', 'description', 'control_ids', 'status', 'last_run', 'result']

    def get_status(self, obj):
        company = self.context.get('company')
        if company:
            try:
                result = CompanyCheckResult.objects.get(company=company, compliance_check=obj)
                return result.status
            except CompanyCheckResult.DoesNotExist:
                pass
        return 'pending'

    def get_last_run(self, obj):
        company = self.context.get('company')
        if company:
            try:
                result = CompanyCheckResult.objects.get(company=company, compliance_check=obj)
                return result.last_run
            except CompanyCheckResult.DoesNotExist:
                pass
        return None

    def get_result(self, obj):
        company = self.context.get('company')
        if company:
            try:
                result = CompanyCheckResult.objects.get(company=company, compliance_check=obj)
                return result.result
            except CompanyCheckResult.DoesNotExist:
                pass
        return None


class IntegrationChecksResponseSerializer(serializers.Serializer):
    integration_id = serializers.CharField()
    checks = ComplianceCheckSerializer(many=True)
    summary = serializers.DictField()


class AllChecksResponseSerializer(serializers.Serializer):
    checks = ComplianceCheckSerializer(many=True)
    summary = serializers.DictField()


class RunCheckResponseSerializer(serializers.Serializer):
    check_id = serializers.CharField()
    status = serializers.CharField()
    message = serializers.CharField()


class AcknowledgeRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True)
    acknowledged_until = serializers.DateField(required=False, allow_null=True)


class AcknowledgeResponseSerializer(serializers.Serializer):
    check_id = serializers.CharField()
    status = serializers.CharField()
    acknowledged_by = serializers.EmailField()
    acknowledged_at = serializers.DateTimeField()
    acknowledged_until = serializers.DateField(allow_null=True)
    reason = serializers.CharField()
