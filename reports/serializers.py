from rest_framework import serializers
from .models import Report

class ReportSerializer(serializers.ModelSerializer):
    generated_by_name = serializers.CharField(source='generated_by.full_name', read_only=True)

    class Meta:
        model = Report
        fields = ['id', 'name', 'report_type', 'filters', 'status', 'file_size',
                 'generated_by', 'generated_by_name', 'team', 'error_message',
                 'created_at', 'completed_at']
        read_only_fields = ['id', 'status', 'file_size', 'generated_by', 'error_message',
                           'created_at', 'completed_at']

class ReportCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ['name', 'report_type', 'filters']