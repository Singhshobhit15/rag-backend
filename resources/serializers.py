from rest_framework import serializers
from .models import Resource

class ResourceSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True)

    class Meta:
        model = Resource
        fields = ['id', 'course', 'module', 'name', 'description', 'file_type', 
                 's3_key', 'file_size', 'mime_type', 'uploaded_by', 'uploaded_by_name',
                 'is_public', 'created_at']
        read_only_fields = ['id', 'uploaded_by', 'created_at']

class PresignedUrlSerializer(serializers.Serializer):
    file_name = serializers.CharField(max_length=255)
    file_type = serializers.CharField(max_length=100)
    course_id = serializers.IntegerField()
    module_id = serializers.IntegerField(required=False)