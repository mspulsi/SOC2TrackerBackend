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
            'security_and_org', 'vendor_management', 'recommended_integrations',
            'soc2_type', 'target_completion_date', 'roadmap',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'recommended_integrations', 'roadmap',
                          'created_at', 'updated_at']


class IntakeSubmitSerializer(serializers.Serializer):
    company_info = serializers.DictField(required=True)
    technical_infrastructure = serializers.DictField(required=True)
    data_handling = serializers.DictField(required=True)
    security_and_org = serializers.DictField(required=True)
    vendor_management = serializers.DictField(required=True)
    target_completion_date = serializers.DateField(required=False, allow_null=True)
    soc2_type = serializers.ChoiceField(choices=['type1', 'type2'], default='type1')


class IntakeResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    company_id = serializers.UUIDField()
    roadmap = serializers.DictField()
    created_at = serializers.DateTimeField()
