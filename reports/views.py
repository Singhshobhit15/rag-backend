from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from accounts.permissions import IsManager
from audit.models import AuditLog
from .models import Report
from .serializers import ReportSerializer, ReportCreateSerializer
from .tasks import generate_report

class ReportViewSet(viewsets.ModelViewSet):
    serializer_class = ReportSerializer
    permission_classes = [IsManager]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report_type', 'status', 'team']

    def get_queryset(self):
        """Strict organization/team-scoped access"""
        user = self.request.user
        
        if user.role == 'SUPER_ADMIN':
            return Report.objects.select_related('generated_by', 'organization', 'team').all()
        elif user.role == 'ADMIN':
            return Report.objects.select_related('generated_by', 'organization', 'team').filter(
                organization=user.organization
            )
        elif user.role == 'MANAGER':
            return Report.objects.select_related('generated_by', 'organization', 'team').filter(
                organization=user.organization,
                team=user.team
            )
        else:
            return Report.objects.none()

    def get_serializer_class(self):
        if self.action == 'create':
            return ReportCreateSerializer
        return ReportSerializer

    def perform_create(self, serializer):
        user = self.request.user
        filters = serializer.validated_data.get('filters', {})
        
        # Validate filters for scope restrictions
        if user.role == 'MANAGER':
            # Manager can only generate reports for their team
            if filters.get('team_id') and str(filters['team_id']) != str(user.team.id):
                raise PermissionDenied("You can only generate reports for your team")
            # Force team filter if not provided
            if not filters.get('team_id'):
                filters['team_id'] = user.team.id
        elif user.role == 'ADMIN':
            # Admin can only generate reports for their organization
            if filters.get('organization_id') and str(filters['organization_id']) != str(user.organization.id):
                raise PermissionDenied("You can only generate reports for your organization")
            # Force organization filter
            filters['organization_id'] = user.organization.id
        
        report = serializer.save(
            generated_by=user,
            organization=user.organization,
            team=user.team if user.role == 'MANAGER' else None,
            filters=filters
        )
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='REPORT_GENERATED',
            obj=report,
            metadata={
                'report_type': report.report_type,
                'filters': report.filters
            },
            request=self.request
        )
        
        # Generate report asynchronously
        generate_report.delay(str(report.id))

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Secure report download with scope validation"""
        report = self.get_object()
        user = request.user
        
        # Strict permission checking
        if user.role == 'SUPER_ADMIN':
            pass  # Full access
        elif user.role == 'ADMIN' and report.organization == user.organization:
            pass  # Organization access
        elif user.role == 'MANAGER' and report.team == user.team:
            pass  # Team access
        elif report.generated_by == user:
            pass  # Own reports
        else:
            raise PermissionDenied("You don't have permission to download this report")
        
        if report.status != 'COMPLETED':
            return Response({'error': 'Report not ready'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate S3 presigned URL
        import boto3
        from django.conf import settings
        
        try:
            s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            
            download_url = s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': settings.AWS_STORAGE_BUCKET_NAME,
                    'Key': report.s3_key
                },
                ExpiresIn=3600
            )
            
            # Audit log download
            AuditLog.log(
                actor=user,
                action='FILE_DOWNLOADED',
                obj=report,
                metadata={'report_name': report.name},
                request=request
            )
            
            return Response({'download_url': download_url})
        except Exception as e:
            return Response(
                {'error': 'Failed to generate download URL'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )