from rest_framework import serializers
from django.db import transaction
from .models import Invitation
from accounts.models import User

class InvitationSerializer(serializers.ModelSerializer):
    invited_by_name = serializers.CharField(source='invited_by.full_name', read_only=True)
    is_valid = serializers.ReadOnlyField()
    
    class Meta:
        model = Invitation
        fields = ['id', 'email', 'role', 'team', 'status', 'expires_at', 'resent_count', 
                 'invited_by_name', 'is_valid', 'created_at', 'updated_at']
        read_only_fields = ['id', 'expires_at', 'status', 'resent_count', 'created_at', 'updated_at']

class InvitationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation
        fields = ['email', 'role', 'team']

    def validate_email(self, value):
        # Check if user already exists
        existing_user = User.objects.filter(email=value).first()
        if existing_user:
            # If same team/org, block
            if existing_user.team == self.context['request'].user.team:
                raise serializers.ValidationError("User already exists in your organization")
            else:
                raise serializers.ValidationError("User exists in different organization")
        return value

    def create(self, validated_data):
        email = validated_data['email']
        
        # Handle existing invitations
        existing_invite = Invitation.objects.filter(email=email, status='PENDING').first()
        if existing_invite:
            if existing_invite.is_expired:
                # Regenerate expired invitation
                existing_invite.regenerate_token()
                return existing_invite
            else:
                raise serializers.ValidationError("Active invitation already exists for this email")
        
        # Check for expired/revoked invitations for role upgrade tracking
        previous_invite = Invitation.objects.filter(email=email).order_by('-created_at').first()
        if previous_invite:
            validated_data['previous_role'] = previous_invite.role
        
        return super().create(validated_data)

class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.UUIDField()
    full_name = serializers.CharField(max_length=255)
    password = serializers.CharField(min_length=8, write_only=True)

    def validate_token(self, value):
        try:
            invitation = Invitation.objects.get(token=value)
            if not invitation.is_valid:
                raise serializers.ValidationError("Invalid or expired invitation")
            self.invitation = invitation
            return value
        except Invitation.DoesNotExist:
            raise serializers.ValidationError("Invalid invitation token")