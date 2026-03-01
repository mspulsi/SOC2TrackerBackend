from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema

from .models import IntakeData
from .serializers import (
    IntakeDataSerializer,
    IntakeSubmitSerializer,
    IntakeResponseSerializer,
)
from .services import determine_recommended_integrations
from .compliance_engine import generate_roadmap


class IntakeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=IntakeSubmitSerializer,
        responses={201: IntakeResponseSerializer},
        description="Submit intake form data and generate compliance roadmap"
    )
    def post(self, request):
        serializer = IntakeSubmitSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Invalid intake data',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        data = serializer.validated_data
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Build the full intake data dict for the compliance engine
        intake_data = {
            'company_info': data.get('company_info', {}),
            'technical_infrastructure': data.get('technical_infrastructure', {}),
            'data_handling': data.get('data_handling', {}),
            'security_and_org': data.get('security_and_org', {}),
            'vendor_management': data.get('vendor_management', {}),
            'target_completion_date': str(data.get('target_completion_date')) if data.get('target_completion_date') else None,
            'soc2_type': data.get('soc2_type', 'type1'),
        }
        
        # Generate the compliance roadmap
        roadmap = generate_roadmap(intake_data)
        
        # Determine recommended integrations
        recommended = determine_recommended_integrations(intake_data)
        
        intake, created = IntakeData.objects.update_or_create(
            company=company,
            defaults={
                'company_info': intake_data['company_info'],
                'technical_infrastructure': intake_data['technical_infrastructure'],
                'data_handling': intake_data['data_handling'],
                'security_and_org': intake_data['security_and_org'],
                'vendor_management': intake_data['vendor_management'],
                'soc2_type': intake_data['soc2_type'],
                'target_completion_date': data.get('target_completion_date'),
                'recommended_integrations': recommended,
                'roadmap': roadmap,
            }
        )
        
        response_data = {
            'id': intake.id,
            'company_id': company.id,
            'roadmap': roadmap,
            'created_at': intake.created_at,
        }
        
        return Response(response_data, status=status.HTTP_201_CREATED)

    @extend_schema(
        responses={200: IntakeDataSerializer},
        description="Get current intake data and roadmap for the authenticated user's company"
    )
    def get(self, request):
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            intake = IntakeData.objects.get(company=company)
        except IntakeData.DoesNotExist:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'No intake data found for this company'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = IntakeDataSerializer(intake)
        return Response(serializer.data)
