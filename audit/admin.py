from django.contrib import admin
from .models import AuditLog

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('actor', 'action', 'content_type', 'object_id', 'ip_address', 'created_at')
    list_filter = ('action', 'content_type', 'created_at')
    search_fields = ('actor__full_name', 'actor__email', 'object_id')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at')
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.role == 'SUPER_ADMIN'