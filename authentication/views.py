from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model
from drf_spectacular.utils import extend_schema

from .serializers import (
    RegisterSerializer,
    RegisterResponseSerializer,
    LoginSerializer,
    LoginResponseSerializer,
    RefreshSerializer,
    RefreshResponseSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RegisterSerializer,
        responses={201: RegisterResponseSerializer},
        description="Create a new user account"
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Invalid registration data',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        
        return Response(
            {
                'id': str(user.id),
                'email': user.email,
                'company_id': str(user.company.id),
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),
            },
            status=status.HTTP_201_CREATED
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=LoginSerializer,
        responses={200: LoginResponseSerializer},
        description="Authenticate user"
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Invalid login data',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = authenticate(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )
        
        if not user:
            return Response(
                {
                    'error': 'authentication_error',
                    'message': 'Invalid email or password'
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'user': {
                'id': str(user.id),
                'email': user.email,
                'company_id': str(user.company.id) if user.company else None,
            }
        })


class RefreshView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshSerializer,
        responses={200: RefreshResponseSerializer},
        description="Refresh access token"
    )
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Invalid refresh token data',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            refresh = RefreshToken(serializer.validated_data['refresh_token'])
            return Response({
                'access_token': str(refresh.access_token)
            })
        except Exception:
            return Response(
                {
                    'error': 'authentication_error',
                    'message': 'Invalid or expired refresh token'
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
