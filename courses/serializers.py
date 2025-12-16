from rest_framework import serializers
from .models import Course, CourseModule

class CourseModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseModule
        fields = ['id', 'title', 'description', 'content', 'order', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']

class CourseSerializer(serializers.ModelSerializer):
    modules = CourseModuleSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'description', 'content', 'visibility', 'team', 'is_active', 
                 'created_by', 'created_by_name', 'created_at', 'updated_at', 'modules']
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']