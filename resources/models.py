from django.db import models
import uuid

class Resource(models.Model):
    TYPE_CHOICES = (
        ('VIDEO', 'Video'),
        ('DOCUMENT', 'Document'),
        ('IMAGE', 'Image'),
        ('AUDIO', 'Audio'),
        ('ARCHIVE', 'Archive'),
        ('OTHER', 'Other'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey('courses.Course', related_name='resources', on_delete=models.CASCADE)
    module = models.ForeignKey('courses.CourseModule', null=True, blank=True, related_name='resources', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    file_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    s3_key = models.CharField(max_length=500)
    file_size = models.BigIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=100, blank=True)
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.course.title})"

    @property
    def file_url(self):
        # This will be implemented with S3 presigned URLs
        return f"s3://{self.s3_key}"