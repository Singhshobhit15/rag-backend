import uuid
from datetime import timedelta
from django.db import models
from django.utils import timezone

class Invitation(models.Model):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('MANAGER', 'Manager'),
        ('EDUCATOR', 'Educator'),
        ('LEARNER', 'Learner'),
    )

    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('EXPIRED', 'Expired'),
        ('REVOKED', 'Revoked'),
    )

    email = models.EmailField(db_index=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE)
    team = models.ForeignKey('organizations.Team', null=True, blank=True, on_delete=models.SET_NULL)
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    invited_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    previous_role = models.CharField(max_length=20, blank=True)
    resent_count = models.IntegerField(default=0)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'status']),
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['token']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['email', 'organization'],
                condition=models.Q(status='PENDING'),
                name='unique_pending_invitation_per_org'
            ),
        ]

    def __str__(self):
        return f"Invitation for {self.email} as {self.role} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(days=7)
        
        if self.status == 'PENDING' and timezone.now() > self.expires_at:
            self.status = 'EXPIRED'
            
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        return self.status == 'PENDING' and not self.is_expired

    def regenerate_token(self):
        """Handle re-invite logic"""
        from accounts.models import User
        
        # Check if user already exists
        existing_user = User.objects.filter(email=self.email).first()
        if existing_user:
            if existing_user.organization == self.organization:
                raise ValueError("User already exists in this organization")
            else:
                raise ValueError("User exists in different organization")
        
        self.token = uuid.uuid4()
        self.expires_at = timezone.now() + timedelta(days=7)
        self.status = 'PENDING'
        self.resent_count += 1
        self.save()
        return self.token

    def revoke(self):
        self.status = 'REVOKED'
        self.save()

    def accept(self):
        if not self.is_valid:
            raise ValueError("Cannot accept invalid invitation")
        self.status = 'ACCEPTED'
        self.accepted_at = timezone.now()
        self.save()