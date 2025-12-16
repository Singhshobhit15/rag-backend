from django.db import models
from django.utils import timezone
import uuid

class Assignment(models.Model):
    STATUS_CHOICES = (
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('OVERDUE', 'Overdue'),
        ('REOPENED', 'Reopened'),
    )

    COMPLETION_RULE_CHOICES = (
        ('ALL_MODULES', 'All Modules'),
        ('PERCENTAGE_BASED', 'Percentage Based'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey('courses.Course', on_delete=models.CASCADE)
    learner = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='assignments')
    assigned_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='assigned_courses')
    due_date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ASSIGNED')
    completion_rule = models.CharField(max_length=20, choices=COMPLETION_RULE_CHOICES, default='ALL_MODULES')
    completion_threshold = models.FloatField(default=100.0)  # For percentage-based completion
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    reopened_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['course', 'learner']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['learner', 'status']),
            models.Index(fields=['course', 'status']),
            models.Index(fields=['due_date']),
            models.Index(fields=['assigned_by']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(due_date__gt=models.F('created_at')),
                name='due_date_after_created'
            ),
            models.CheckConstraint(
                check=models.Q(completion_threshold__gte=0, completion_threshold__lte=100),
                name='valid_completion_threshold'
            ),
        ]

    def __str__(self):
        return f"{self.learner.full_name} - {self.course.title}"

    @property
    def is_overdue(self):
        return self.due_date < timezone.now() and self.status not in ['COMPLETED']

    @property
    def completion_percentage(self):
        progress_records = self.progress_records.all()
        if not progress_records:
            return 0
        
        total_modules = self.course.modules.count()
        if total_modules == 0:
            return 0
            
        if self.completion_rule == 'ALL_MODULES':
            completed_modules = progress_records.filter(completed=True).count()
            return (completed_modules / total_modules) * 100
        else:
            # Average progress across all modules
            total_progress = sum(p.progress_percent for p in progress_records)
            return total_progress / total_modules if total_modules > 0 else 0

    def check_completion(self):
        """Check if assignment should be marked as completed"""
        if self.completion_rule == 'ALL_MODULES':
            total_modules = self.course.modules.count()
            completed_modules = self.progress_records.filter(completed=True).count()
            is_complete = completed_modules == total_modules and total_modules > 0
        else:  # PERCENTAGE_BASED
            is_complete = self.completion_percentage >= self.completion_threshold
        
        if is_complete and self.status != 'COMPLETED':
            self.status = 'COMPLETED'
            self.completed_at = timezone.now()
            self.save()
        elif not is_complete and self.status == 'COMPLETED':
            self.status = 'REOPENED'
            self.reopened_at = timezone.now()
            self.completed_at = None
            self.save()
        
        return is_complete

    def reopen(self):
        """Manually reopen a completed assignment"""
        if self.status == 'COMPLETED':
            self.status = 'REOPENED'
            self.reopened_at = timezone.now()
            self.completed_at = None
            self.save()

class AssignmentProgress(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(Assignment, related_name='progress_records', on_delete=models.CASCADE)
    module_id = models.UUIDField()
    progress_percent = models.FloatField(default=0)
    time_spent_seconds = models.IntegerField(default=0)
    last_position = models.JSONField(null=True, blank=True)  # Video timestamp, page number, etc.
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['assignment', 'module_id']
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['assignment', 'completed']),
            models.Index(fields=['module_id']),
            models.Index(fields=['updated_at']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(progress_percent__gte=0, progress_percent__lte=100),
                name='valid_progress_percent'
            ),
            models.CheckConstraint(
                check=models.Q(time_spent_seconds__gte=0),
                name='valid_time_spent'
            ),
        ]

    def __str__(self):
        return f"{self.assignment} - Module {self.module_id} ({self.progress_percent}%)"

    def save(self, *args, **kwargs):
        # Auto-set completed_at when marked as completed
        if self.completed and not self.completed_at:
            self.completed_at = timezone.now()
        elif not self.completed:
            self.completed_at = None
            
        # Auto-set progress to 100% when completed
        if self.completed and self.progress_percent < 100:
            self.progress_percent = 100
            
        super().save(*args, **kwargs)
        
        # Update assignment status
        if self.assignment.status == 'ASSIGNED' and self.progress_percent > 0:
            self.assignment.status = 'IN_PROGRESS'
            self.assignment.started_at = timezone.now()
            self.assignment.save()
        
        # Check if assignment is now complete
        self.assignment.check_completion()