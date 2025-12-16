from django.contrib import admin
from .models import Report

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('name', 'report_type', 'status', 'generated_by', 'team', 'created_at')
    list_filter = ('report_type', 'status', 'team', 'created_at')
    search_fields = ('name', 'generated_by__full_name')
    ordering = ('-created_at',)
    readonly_fields = ('id', 's3_key', 'file_size', 'error_message')