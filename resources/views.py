import boto3
from django.conf import settings
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from accounts.permissions import IsEducator
from .models import Resource
from .serializers import ResourceSerializer, PresignedUrlSerializer

class ResourceListCreateView(generics.ListCreateAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsEducator]

    def get_queryset(self):
        course_id = self.kwargs.get('course_id')
        if course_id:
            return Resource.objects.filter(course_id=course_id)
        return Resource.objects.filter(course__created_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)

@api_view(['POST'])
def get_presigned_url(request):
    serializer = PresignedUrlSerializer(data=request.data)
    if serializer.is_valid():
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        
        file_name = serializer.validated_data['file_name']
        file_type = serializer.validated_data['file_type']
        
        # Generate unique S3 key
        import uuid
        s3_key = f"resources/{uuid.uuid4()}/{file_name}"
        
        try:
            presigned_url = s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': settings.AWS_STORAGE_BUCKET_NAME,
                    'Key': s3_key,
                    'ContentType': file_type
                },
                ExpiresIn=3600  # 1 hour
            )
            
            return Response({
                'upload_url': presigned_url,
                's3_key': s3_key
            })
        except Exception as e:
            return Response(
                {'error': 'Failed to generate upload URL'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def get_download_url(request, resource_id):
    try:
        resource = Resource.objects.get(id=resource_id)
        
        # Check permissions
        if not (request.user.is_admin_or_above or 
                resource.course.created_by == request.user or
                resource.is_public):
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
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
                'Key': resource.s3_key
            },
            ExpiresIn=3600
        )
        
        return Response({'download_url': download_url})
    except Resource.DoesNotExist:
        return Response({'error': 'Resource not found'}, status=status.HTTP_404_NOT_FOUND)