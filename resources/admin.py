from django.contrib import admin
from .models import Resource

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'course', 'file_type', 'uploaded_by', 'is_public', 'created_at')
    list_filter = ('file_type', 'is_public', 'created_at')
    search_fields = ('name', 'course__title', 'uploaded_by__full_name')
    ordering = ('-created_at',)