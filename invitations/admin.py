from django.contrib import admin
from .models import Invitation

@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ('email', 'role', 'invited_by', 'is_used', 'expires_at', 'created_at')
    list_filter = ('role', 'is_used', 'expires_at', 'created_at')
    search_fields = ('email', 'invited_by__full_name')
    ordering = ('-created_at',)
    readonly_fields = ('token',)