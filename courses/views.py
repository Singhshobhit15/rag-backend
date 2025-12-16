from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from accounts.permissions import IsEducator, IsOwnerOrReadOnly, IsOrganizationMember
from audit.models import AuditLog
from .models import Course, CourseModule
from .serializers import CourseSerializer, CourseModuleSerializer

class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [IsEducator, IsOrganizationMember]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['visibility', 'team', 'is_active']

    def get_queryset(self):
        """Enforce role-based queryset filtering"""
        user = self.request.user
        
        if user.role == 'SUPER_ADMIN':
            return Course.objects.select_related('organization', 'team', 'created_by').all()
        elif user.role == 'ADMIN':
            return Course.objects.select_related('organization', 'team', 'created_by').filter(
                organization=user.organization
            )
        elif user.role == 'MANAGER':
            return Course.objects.select_related('organization', 'team', 'created_by').filter(
                organization=user.organization,
                team=user.team
            )
        elif user.role == 'EDUCATOR':
            return Course.objects.select_related('organization', 'team', 'created_by').filter(
                created_by=user
            )
        else:  # LEARNER
            from assignments.models import Assignment
            assigned_courses = Assignment.objects.filter(learner=user).values_list('course', flat=True)
            return Course.objects.select_related('organization', 'team', 'created_by').filter(
                id__in=assigned_courses
            )

    def perform_create(self, serializer):
        if self.request.user.role not in ['SUPER_ADMIN', 'ADMIN', 'EDUCATOR']:
            raise PermissionDenied("Only educators and above can create courses")
        
        course = serializer.save(
            created_by=self.request.user,
            organization=self.request.user.organization,
            team=self.request.user.team
        )
        
        # Audit log
        AuditLog.log(
            actor=self.request.user,
            action='CREATE',
            obj=course,
            metadata={'title': course.title, 'visibility': course.visibility},
            request=self.request
        )

    def perform_update(self, serializer):
        obj = self.get_object()
        user = self.request.user
        
        # Object-level permission check
        if user.role == 'EDUCATOR' and obj.created_by != user:
            raise PermissionDenied("You can only modify courses you created")
        elif user.role == 'MANAGER' and obj.team != user.team:
            raise PermissionDenied("You can only modify courses in your team")
        elif user.role == 'ADMIN' and obj.organization != user.organization:
            raise PermissionDenied("You can only modify courses in your organization")
        
        course = serializer.save()
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='UPDATE',
            obj=course,
            metadata={'title': course.title, 'changes': serializer.validated_data.keys()},
            request=self.request
        )

    def perform_destroy(self, instance):
        user = self.request.user
        
        # Object-level permission check
        if user.role == 'EDUCATOR' and instance.created_by != user:
            raise PermissionDenied("You can only delete courses you created")
        elif user.role == 'MANAGER' and instance.team != user.team:
            raise PermissionDenied("You can only delete courses in your team")
        elif user.role == 'ADMIN' and instance.organization != user.organization:
            raise PermissionDenied("You can only delete courses in your organization")
        
        # Audit log before deletion
        AuditLog.log(
            actor=user,
            action='DELETE',
            obj=instance,
            metadata={'title': instance.title},
            request=self.request
        )
        
        instance.delete()

class CourseModuleViewSet(viewsets.ModelViewSet):
    serializer_class = CourseModuleSerializer
    permission_classes = [IsEducator]

    def get_queryset(self):
        """Filter modules based on course access"""
        user = self.request.user
        course_id = self.kwargs.get('course_pk')
        
        if user.role == 'SUPER_ADMIN':
            return CourseModule.objects.filter(course_id=course_id)
        elif user.role in ['ADMIN', 'MANAGER']:
            return CourseModule.objects.filter(
                course_id=course_id,
                course__organization=user.organization
            )
        elif user.role == 'EDUCATOR':
            return CourseModule.objects.filter(
                course_id=course_id,
                course__created_by=user
            )
        else:  # LEARNER
            from assignments.models import Assignment
            if Assignment.objects.filter(learner=user, course_id=course_id).exists():
                return CourseModule.objects.filter(course_id=course_id)
            return CourseModule.objects.none()

    def perform_create(self, serializer):
        course_id = self.kwargs.get('course_pk')
        course = Course.objects.get(id=course_id)
        
        # Check course ownership
        user = self.request.user
        if user.role == 'EDUCATOR' and course.created_by != user:
            raise PermissionDenied("You can only add modules to courses you created")
        
        module = serializer.save(course=course)
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='CREATE',
            obj=module,
            metadata={'course_title': course.title, 'module_title': module.title},
            request=self.request
        )