from django.db import models
import uuid

class Report(models.Model):
    TYPE_CHOICES = (
        ('PROGRESS', 'Progress Report'),
        ('COMPLETION', 'Completion Report'),
        ('TEAM_SUMMARY', 'Team Summary'),
        ('COURSE_ANALYTICS', 'Course Analytics'),
        ('AUDIT_LOG', 'Audit Log Report'),
    )

    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    report_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    filters = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    s3_key = models.CharField(max_length=500, blank=True)
    file_size = models.BigIntegerField(null=True, blank=True)
    generated_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE)
    team = models.ForeignKey('organizations.Team', null=True, blank=True, on_delete=models.SET_NULL)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['generated_by']),
            models.Index(fields=['report_type', 'status']),
        ]

    def __str__(self):
        return f"{self.name} ({self.report_type})"