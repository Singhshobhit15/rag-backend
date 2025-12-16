from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Invitation

@shared_task
def send_invitation_email(invitation_id):
    try:
        invitation = Invitation.objects.get(id=invitation_id)
        
        subject = f'Invitation to join {settings.SITE_NAME or "Learning Platform"}'
        message = f"""
        Hello,
        
        You have been invited to join our learning platform as a {invitation.get_role_display()}.
        
        Please click the link below to accept your invitation and set up your account:
        {settings.FRONTEND_URL}/accept-invitation/{invitation.token}
        
        This invitation will expire on {invitation.expires_at.strftime('%B %d, %Y at %I:%M %p')}.
        
        Best regards,
        The Learning Platform Team
        """
        
        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            [invitation.email],
            fail_silently=False,
        )
        
        return f"Invitation email sent to {invitation.email}"
    except Invitation.DoesNotExist:
        return f"Invitation {invitation_id} not found"
    except Exception as e:
        return f"Failed to send invitation email: {str(e)}"