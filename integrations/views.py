from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.http import HttpResponseRedirect
from drf_spectacular.utils import extend_schema
import urllib.parse

from .models import Integration, CompanyIntegration, SyncJob
from .serializers import (
    IntegrationSerializer,
    IntegrationDetailSerializer,
    IntegrationListResponseSerializer,
    ConnectResponseSerializer,
    DisconnectResponseSerializer,
    SyncResponseSerializer,
    SyncStatusSerializer,
)
from .services import connect_integration, disconnect_integration, start_sync


class IntegrationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: IntegrationListResponseSerializer},
        description="List all available integrations with their connection status"
    )
    def get(self, request):
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        integrations = Integration.objects.filter(is_active=True)
        
        recommended = []
        try:
            intake = company.intake_data
            recommended = intake.recommended_integrations or []
        except Exception:
            pass
        
        serializer = IntegrationSerializer(
            integrations,
            many=True,
            context={
                'company': company,
                'recommended_integrations': recommended
            }
        )
        
        connected_count = CompanyIntegration.objects.filter(
            company=company,
            status='connected'
        ).count()
        
        recommended_connected = CompanyIntegration.objects.filter(
            company=company,
            status='connected',
            integration_id__in=recommended
        ).count()
        
        return Response({
            'integrations': serializer.data,
            'summary': {
                'total': integrations.count(),
                'connected': connected_count,
                'recommended': len(recommended),
                'recommended_connected': recommended_connected,
            }
        })


class IntegrationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: IntegrationDetailSerializer},
        description="Get details for a specific integration"
    )
    def get(self, request, integration_id):
        company = request.user.company
        
        integration = get_object_or_404(Integration, id=integration_id, is_active=True)
        
        recommended = []
        try:
            intake = company.intake_data
            recommended = intake.recommended_integrations or []
        except Exception:
            pass
        
        serializer = IntegrationDetailSerializer(
            integration,
            context={
                'company': company,
                'recommended_integrations': recommended
            }
        )
        
        return Response(serializer.data)


class IntegrationConnectView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: ConnectResponseSerializer},
        description="Connect an integration with provided credentials"
    )
    def post(self, request, integration_id):
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        integration = get_object_or_404(Integration, id=integration_id, is_active=True)
        
        company_integration, _ = CompanyIntegration.objects.get_or_create(
            company=company,
            integration=integration,
            defaults={'status': 'connecting'}
        )
        
        credentials = request.data
        success, message = connect_integration(company_integration, credentials)
        
        if success:
            return Response({
                'id': integration_id,
                'status': company_integration.status,
                'last_sync': company_integration.last_sync,
                'message': message,
            })
        else:
            return Response(
                {
                    'error': 'connection_failed',
                    'message': message,
                    'details': {}
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class IntegrationDisconnectView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: DisconnectResponseSerializer},
        description="Disconnect an integration"
    )
    def delete(self, request, integration_id):
        company = request.user.company
        
        try:
            company_integration = CompanyIntegration.objects.get(
                company=company,
                integration_id=integration_id
            )
        except CompanyIntegration.DoesNotExist:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'Integration not connected'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        disconnect_integration(company_integration)
        
        return Response({
            'id': integration_id,
            'status': 'not_connected',
            'message': 'Integration disconnected. Credentials have been removed.',
        })


class IntegrationSyncView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={202: SyncResponseSerializer},
        description="Trigger a manual sync/rescan for an integration"
    )
    def post(self, request, integration_id):
        company = request.user.company
        
        try:
            company_integration = CompanyIntegration.objects.get(
                company=company,
                integration_id=integration_id,
                status='connected'
            )
        except CompanyIntegration.DoesNotExist:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'Integration not connected'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        sync_job = start_sync(company_integration)
        
        return Response(
            {
                'id': integration_id,
                'sync_job_id': sync_job.id,
                'status': 'syncing',
                'message': 'Sync started. This may take a few minutes.',
            },
            status=status.HTTP_202_ACCEPTED
        )


class IntegrationSyncStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: SyncStatusSerializer},
        description="Check the status of a sync job"
    )
    def get(self, request, integration_id):
        company = request.user.company
        
        try:
            company_integration = CompanyIntegration.objects.get(
                company=company,
                integration_id=integration_id
            )
        except CompanyIntegration.DoesNotExist:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'Integration not found'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        sync_job = company_integration.sync_jobs.order_by('-created_at').first()
        
        if not sync_job:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'No sync job found for this integration'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = SyncStatusSerializer(sync_job)
        return Response(serializer.data)


class OAuthCallbackView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, integration_id):
        """
        Handle OAuth callback from integration services.
        """
        code = request.query_params.get('code')
        state = request.query_params.get('state')
        error = request.query_params.get('error')
        
        frontend_url = settings.FRONTEND_URL
        
        if error:
            redirect_url = f"{frontend_url}/integrations?error={urllib.parse.quote(error)}"
            return HttpResponseRedirect(redirect_url)
        
        if not code or not state:
            redirect_url = f"{frontend_url}/integrations?error=missing_params"
            return HttpResponseRedirect(redirect_url)
        
        redirect_url = f"{frontend_url}/integrations?success=true&integration={integration_id}"
        return HttpResponseRedirect(redirect_url)


class WebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, integration_id):
        """
        Receive webhooks from integrated services.
        """
        return Response({'received': True})
