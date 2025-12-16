import uuid
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

class AuditLog(models.Model):
    ACTION_CHOICES = (
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('INVITE_SENT', 'Invitation Sent'),
        ('INVITE_ACCEPTED', 'Invitation Accepted'),
        ('INVITE_REVOKED', 'Invitation Revoked'),
        ('ASSIGNMENT_CREATED', 'Assignment Created'),
        ('PROGRESS_UPDATED', 'Progress Updated'),
        ('ROLE_CHANGED', 'Role Changed'),
        ('COURSE_ASSIGNED', 'Course Assigned'),
        ('COURSE_COMPLETED', 'Course Completed'),
        ('REPORT_GENERATED', 'Report Generated'),
        ('FILE_UPLOADED', 'File Uploaded'),
        ('FILE_DOWNLOADED', 'File Downloaded'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey('accounts.User', null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, db_index=True)
    
    # Generic foreign key to any model
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=255)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    # Additional context
    metadata = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    organization = models.ForeignKey('organizations.Organization', null=True, blank=True, on_delete=models.SET_NULL)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['actor', 'action']),
            models.Index(fields=['content_type', 'object_id']),
            models.Index(fields=['organization', 'created_at']),
            models.Index(fields=['action', 'created_at']),
        ]

    def __str__(self):
        actor_name = self.actor.full_name if self.actor else 'System'
        return f"{actor_name} {self.action} {self.content_type.model} at {self.created_at}"

    @classmethod
    def log(cls, actor, action, obj, metadata=None, request=None):
        """Convenience method to create audit logs"""
        audit_data = {
            'actor': actor,
            'action': action,
            'content_object': obj,
            'metadata': metadata or {},
        }
        
        if actor and hasattr(actor, 'organization'):
            audit_data['organization'] = actor.organization
        
        if request:
            audit_data.update({
                'ip_address': cls._get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            })
        
        return cls.objects.create(**audit_data)

    @staticmethod
    def _get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip