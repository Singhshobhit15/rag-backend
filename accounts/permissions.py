from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied

class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'SUPER_ADMIN'

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['SUPER_ADMIN', 'ADMIN']

class IsManager(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['SUPER_ADMIN', 'ADMIN', 'MANAGER']

class IsEducator(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['SUPER_ADMIN', 'ADMIN', 'MANAGER', 'EDUCATOR']

class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        return hasattr(obj, 'created_by') and obj.created_by == request.user

class IsOrganizationMember(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_super_admin:
            return True
        
        # Check organization membership
        if hasattr(obj, 'organization'):
            return obj.organization == user.organization
        elif hasattr(obj, 'team') and obj.team:
            return obj.team.organization == user.organization
        elif hasattr(obj, 'learner'):
            return obj.learner.organization == user.organization
        
        return False

class IsTeamMemberOrAbove(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role in ['SUPER_ADMIN', 'ADMIN']:
            return True
        
        # Team-level access
        if hasattr(obj, 'team'):
            return obj.team == user.team
        elif hasattr(obj, 'learner'):
            return obj.learner.team == user.team
        
        return False