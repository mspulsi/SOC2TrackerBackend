from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema

from .models import ComplianceCheck, CompanyCheckResult
from .serializers import (
    ComplianceCheckSerializer,
    IntegrationChecksResponseSerializer,
    AllChecksResponseSerializer,
    RunCheckResponseSerializer,
    AcknowledgeRequestSerializer,
    AcknowledgeResponseSerializer,
)
from integrations.models import Integration, CompanyIntegration


class IntegrationChecksView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: IntegrationChecksResponseSerializer},
        description="Get all compliance checks for an integration"
    )
    def get(self, request, integration_id):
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
        
        checks = ComplianceCheck.objects.filter(integration=integration, is_active=True)
        
        status_filter = request.query_params.get('status')
        control_id = request.query_params.get('control_id')
        
        if status_filter or control_id:
            check_ids = []
            for check in checks:
                try:
                    result = CompanyCheckResult.objects.get(company=company, compliance_check=check)
                    if status_filter and result.status != status_filter:
                        continue
                    if control_id and control_id not in check.control_ids:
                        continue
                    check_ids.append(check.id)
                except CompanyCheckResult.DoesNotExist:
                    if status_filter == 'pending':
                        if control_id and control_id not in check.control_ids:
                            continue
                        check_ids.append(check.id)
            checks = checks.filter(id__in=check_ids)
        
        serializer = ComplianceCheckSerializer(
            checks,
            many=True,
            context={'company': company}
        )
        
        results = CompanyCheckResult.objects.filter(company=company, compliance_check__integration=integration)
        summary = {
            'total': checks.count(),
            'passed': results.filter(status='passed').count(),
            'failed': results.filter(status='failed').count(),
            'warning': results.filter(status='warning').count(),
            'pending': checks.count() - results.count(),
            'not_applicable': results.filter(status='not_applicable').count(),
        }
        
        return Response({
            'integration_id': integration_id,
            'checks': serializer.data,
            'summary': summary,
        })


class AllChecksView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: AllChecksResponseSerializer},
        description="Get all compliance checks across all integrations"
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
        
        checks = ComplianceCheck.objects.filter(is_active=True)
        
        status_filter = request.query_params.get('status')
        integration_id = request.query_params.get('integration_id')
        control_id = request.query_params.get('control_id')
        
        if integration_id:
            checks = checks.filter(integration_id=integration_id)
        
        if status_filter or control_id:
            check_ids = []
            for check in checks:
                try:
                    result = CompanyCheckResult.objects.get(company=company, compliance_check=check)
                    if status_filter and result.status != status_filter:
                        continue
                    if control_id and control_id not in check.control_ids:
                        continue
                    check_ids.append(check.id)
                except CompanyCheckResult.DoesNotExist:
                    if status_filter == 'pending':
                        if control_id and control_id not in check.control_ids:
                            continue
                        check_ids.append(check.id)
            checks = checks.filter(id__in=check_ids)
        
        serializer = ComplianceCheckSerializer(
            checks,
            many=True,
            context={'company': company}
        )
        
        results = CompanyCheckResult.objects.filter(company=company)
        
        by_integration = {}
        connected_integrations = CompanyIntegration.objects.filter(
            company=company,
            status='connected'
        ).values_list('integration_id', flat=True)
        
        for int_id in connected_integrations:
            int_results = results.filter(compliance_check__integration_id=int_id)
            int_checks = ComplianceCheck.objects.filter(integration_id=int_id, is_active=True)
            by_integration[int_id] = {
                'total': int_checks.count(),
                'passed': int_results.filter(status='passed').count(),
                'failed': int_results.filter(status='failed').count(),
                'warning': int_results.filter(status='warning').count(),
            }
        
        summary = {
            'total': checks.count(),
            'passed': results.filter(status='passed').count(),
            'failed': results.filter(status='failed').count(),
            'warning': results.filter(status='warning').count(),
            'by_integration': by_integration,
        }
        
        return Response({
            'checks': serializer.data,
            'summary': summary,
        })


class RunCheckView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={202: RunCheckResponseSerializer},
        description="Manually run a specific compliance check"
    )
    def post(self, request, check_id):
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        check = get_object_or_404(ComplianceCheck, id=check_id, is_active=True)
        
        try:
            company_integration = CompanyIntegration.objects.get(
                company=company,
                integration=check.integration,
                status='connected'
            )
        except CompanyIntegration.DoesNotExist:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Integration not connected'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result, _ = CompanyCheckResult.objects.update_or_create(
            company=company,
            compliance_check=check,
            defaults={
                'status': 'running',
                'last_run': timezone.now(),
            }
        )
        
        import random
        statuses = ['passed', 'passed', 'passed', 'failed', 'warning']
        result.status = random.choice(statuses)
        result.result = {
            'passed': result.status == 'passed',
            'message': f'Check completed with status: {result.status}',
            'details': 'Simulated check result',
        }
        result.save()
        
        return Response(
            {
                'check_id': check_id,
                'status': 'running',
                'message': 'Check started',
            },
            status=status.HTTP_202_ACCEPTED
        )


class AcknowledgeCheckView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=AcknowledgeRequestSerializer,
        responses={200: AcknowledgeResponseSerializer},
        description="Acknowledge a failed check (mark as accepted risk)"
    )
    def post(self, request, check_id):
        company = request.user.company
        
        if not company:
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'User is not associated with a company'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = AcknowledgeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'validation_error',
                    'message': 'Invalid acknowledgment data',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        check = get_object_or_404(ComplianceCheck, id=check_id, is_active=True)
        
        try:
            result = CompanyCheckResult.objects.get(company=company, compliance_check=check)
        except CompanyCheckResult.DoesNotExist:
            return Response(
                {
                    'error': 'not_found',
                    'message': 'No check result found'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        result.status = 'acknowledged'
        result.acknowledged_by = request.user
        result.acknowledged_at = timezone.now()
        result.acknowledged_until = serializer.validated_data.get('acknowledged_until')
        result.acknowledgment_reason = serializer.validated_data['reason']
        result.save()
        
        return Response({
            'check_id': check_id,
            'status': 'acknowledged',
            'acknowledged_by': request.user.email,
            'acknowledged_at': result.acknowledged_at,
            'acknowledged_until': result.acknowledged_until,
            'reason': result.acknowledgment_reason,
        })
