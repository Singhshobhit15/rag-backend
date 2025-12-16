from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from accounts.models import User
from accounts.permissions import IsAdmin
from audit.models import AuditLog
from .models import Invitation
from .serializers import InvitationSerializer, InvitationCreateSerializer, AcceptInvitationSerializer
from .tasks import send_invitation_email

class InvitationViewSet(viewsets.ModelViewSet):
    serializer_class = InvitationSerializer
    permission_classes = [IsAdmin]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'role', 'team']

    def get_queryset(self):
        """Organization-scoped invitation access"""
        user = self.request.user
        
        if user.role == 'SUPER_ADMIN':
            return Invitation.objects.select_related('invited_by', 'organization', 'team').all()
        elif user.role == 'ADMIN':
            return Invitation.objects.select_related('invited_by', 'organization', 'team').filter(
                organization=user.organization
            )
        else:
            return Invitation.objects.none()

    def get_serializer_class(self):
        if self.action == 'create':
            return InvitationCreateSerializer
        return InvitationSerializer

    def perform_create(self, serializer):
        user = self.request.user
        email = serializer.validated_data['email']
        role = serializer.validated_data['role']
        
        # Role hierarchy validation
        if user.role == 'ADMIN' and role in ['SUPER_ADMIN', 'ADMIN']:
            raise PermissionDenied("Admins cannot invite Super Admins or other Admins")
        
        # Handle existing invitations and users
        existing_user = User.objects.filter(email=email).first()
        if existing_user:
            if existing_user.organization == user.organization:
                raise PermissionDenied("User already exists in your organization")
            else:
                raise PermissionDenied("User exists in different organization")
        
        # Check for existing pending invitations
        existing_invite = Invitation.objects.filter(
            email=email, 
            organization=user.organization,
            status='PENDING'
        ).first()
        
        if existing_invite:
            if existing_invite.is_expired:
                # Regenerate expired invitation
                existing_invite.regenerate_token()
                invitation = existing_invite
            else:
                raise PermissionDenied("Active invitation already exists for this email")
        else:
            # Create new invitation
            invitation = serializer.save(
                invited_by=user,
                organization=user.organization
            )
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='INVITE_SENT',
            obj=invitation,
            metadata={
                'email': invitation.email,
                'role': invitation.role,
                'team': invitation.team.name if invitation.team else None,
                'resent': existing_invite is not None
            },
            request=self.request
        )
        
        # Send invitation email
        send_invitation_email.delay(str(invitation.id))

    @action(detail=True, methods=['post'])
    def resend(self, request, pk=None):
        """Resend invitation email"""
        invitation = self.get_object()
        
        if invitation.status != 'PENDING':
            return Response({'error': 'Can only resend pending invitations'}, status=status.HTTP_400_BAD_REQUEST)
        
        if invitation.is_expired:
            invitation.regenerate_token()
        
        # Audit log
        AuditLog.log(
            actor=request.user,
            action='INVITE_SENT',
            obj=invitation,
            metadata={
                'email': invitation.email,
                'action': 'resent'
            },
            request=request
        )
        
        send_invitation_email.delay(str(invitation.id))
        return Response({'message': 'Invitation resent successfully'})

    @action(detail=True, methods=['post'])
    def revoke(self, request, pk=None):
        """Revoke invitation"""
        invitation = self.get_object()
        
        if invitation.status != 'PENDING':
            return Response({'error': 'Can only revoke pending invitations'}, status=status.HTTP_400_BAD_REQUEST)
        
        invitation.revoke()
        
        # Audit log
        AuditLog.log(
            actor=request.user,
            action='INVITE_REVOKED',
            obj=invitation,
            metadata={'email': invitation.email},
            request=request
        )
        
        return Response({'message': 'Invitation revoked successfully'})

@api_view(['POST'])
@permission_classes([AllowAny])
def accept_invitation(request):
    """Accept invitation and create user account"""
    serializer = AcceptInvitationSerializer(data=request.data)
    if serializer.is_valid():
        invitation = serializer.invitation
        
        with transaction.atomic():
            # Create user account
            user = User.objects.create_user(
                email=invitation.email,
                full_name=serializer.validated_data['full_name'],
                role=invitation.role,
                organization=invitation.organization,
                team=invitation.team,
                is_active=True
            )
            user.set_password(serializer.validated_data['password'])
            user.save()
            
            # Mark invitation as accepted
            invitation.accept()
            
            # Audit log
            AuditLog.log(
                actor=user,
                action='INVITE_ACCEPTED',
                obj=invitation,
                metadata={
                    'email': invitation.email,
                    'role': invitation.role,
                    'previous_role': invitation.previous_role,
                    'organization': invitation.organization.name
                },
                request=request
            )
        
        return Response({'message': 'Account created successfully'})
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)