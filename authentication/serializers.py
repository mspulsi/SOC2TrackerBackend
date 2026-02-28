from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from core.models import Company

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    company_name = serializers.CharField(required=True, max_length=255)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def create(self, validated_data):
        company = Company.objects.create(name=validated_data['company_name'])
        
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            company=company
        )
        
        return user


class RegisterResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    company_id = serializers.UUIDField()
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class LoginResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    user = serializers.DictField()


class RefreshSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(required=True)


class RefreshResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source='company.id', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'company_id']
        read_only_fields = ['id', 'email', 'company_id']
