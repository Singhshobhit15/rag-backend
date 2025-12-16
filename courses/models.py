from django.db import models

class Course(models.Model):
    VISIBILITY_CHOICES = (
        ('PUBLIC', 'Public'),
        ('ORGANIZATION', 'Organization'),
        ('TEAM', 'Team Only'),
        ('PRIVATE', 'Private'),
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    content = models.JSONField(default=dict)
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default='ORGANIZATION')
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE)
    team = models.ForeignKey('organizations.Team', null=True, blank=True, on_delete=models.SET_NULL)
    created_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'is_active']),
            models.Index(fields=['created_by']),
            models.Index(fields=['visibility']),
        ]

    def __str__(self):
        return self.title

class CourseModule(models.Model):
    course = models.ForeignKey(Course, related_name='modules', on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    content = models.JSONField(default=dict)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']
        unique_together = ['course', 'order']
        indexes = [
            models.Index(fields=['course', 'is_active']),
            models.Index(fields=['order']),
        ]

    def __str__(self):
        return f"{self.course.title} - {self.title}"