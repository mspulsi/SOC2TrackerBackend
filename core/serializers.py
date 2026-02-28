from rest_framework import serializers
from .models import Company, IntakeData


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class IntakeDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = IntakeData
        fields = [
            'id', 'company_info', 'technical_infrastructure', 'data_handling',
            'security_posture', 'access_control', 'vendor_management',
            'business_continuity', 'recommended_integrations', 'soc2_type',
            'trust_service_criteria', 'target_completion_date',
            'estimated_sprints', 'estimated_controls', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'recommended_integrations', 'estimated_sprints', 
                          'estimated_controls', 'created_at', 'updated_at']


class IntakeSubmitSerializer(serializers.Serializer):
    company_info = serializers.DictField(required=True)
    technical_infrastructure = serializers.DictField(required=True)
    data_handling = serializers.DictField(required=True)
    security_posture = serializers.DictField(required=True)
    access_control = serializers.DictField(required=True)
    vendor_management = serializers.DictField(required=True)
    business_continuity = serializers.DictField(required=True)
    target_completion_date = serializers.DateField(required=False, allow_null=True)
    soc2_type = serializers.ChoiceField(choices=['type1', 'type2'], default='type1')
    trust_service_criteria = serializers.ListField(
        child=serializers.CharField(),
        default=['security']
    )


class IntakeResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    company_id = serializers.UUIDField()
    recommended_integrations = serializers.ListField(child=serializers.CharField())
    estimated_sprints = serializers.IntegerField()
    estimated_controls = serializers.IntegerField()
    created_at = serializers.DateTimeField()
