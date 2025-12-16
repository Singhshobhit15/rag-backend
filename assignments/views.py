from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models, transaction
from accounts.permissions import IsManager, IsTeamMemberOrAbove
from audit.models import AuditLog
from .models import Assignment, AssignmentProgress
from .serializers import AssignmentSerializer, AssignmentProgressSerializer, BulkAssignmentSerializer

class AssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = AssignmentSerializer
    permission_classes = [IsManager]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'course', 'learner']

    def get_queryset(self):
        """Strict role-based queryset filtering"""
        user = self.request.user
        
        if user.role == 'SUPER_ADMIN':
            return Assignment.objects.select_related('learner', 'course', 'assigned_by').all()
        elif user.role == 'ADMIN':
            return Assignment.objects.select_related('learner', 'course', 'assigned_by').filter(
                learner__organization=user.organization
            )
        elif user.role == 'MANAGER':
            return Assignment.objects.select_related('learner', 'course', 'assigned_by').filter(
                learner__team=user.team
            )
        elif user.role == 'EDUCATOR':
            return Assignment.objects.select_related('learner', 'course', 'assigned_by').filter(
                course__created_by=user
            )
        else:  # LEARNER
            return Assignment.objects.select_related('learner', 'course', 'assigned_by').filter(
                learner=user
            )

    def perform_create(self, serializer):
        user = self.request.user
        learner = serializer.validated_data['learner']
        course = serializer.validated_data['course']
        
        # Enforce scope restrictions
        if user.role == 'MANAGER':
            if learner.team != user.team:
                raise PermissionDenied("You can only assign courses to learners in your team")
        elif user.role == 'EDUCATOR':
            if course.created_by != user:
                raise PermissionDenied("You can only assign courses you created")
        elif user.role == 'ADMIN':
            if learner.organization != user.organization:
                raise PermissionDenied("You can only assign courses to learners in your organization")
        
        assignment = serializer.save(assigned_by=user)
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='ASSIGNMENT_CREATED',
            obj=assignment,
            metadata={
                'course_title': assignment.course.title,
                'learner_email': assignment.learner.email,
                'due_date': assignment.due_date.isoformat()
            },
            request=self.request
        )

    @action(detail=False, methods=['post'])
    def bulk_assign(self, request):
        serializer = BulkAssignmentSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            course = serializer.validated_data['course']
            learner_ids = serializer.validated_data['learner_ids']
            due_date = serializer.validated_data['due_date']
            
            # Validate course ownership for educators
            if user.role == 'EDUCATOR' and course.created_by != user:
                raise PermissionDenied("You can only assign courses you created")
            
            # Validate learner scope
            from accounts.models import User
            learners = User.objects.filter(id__in=learner_ids)
            
            for learner in learners:
                if user.role == 'MANAGER' and learner.team != user.team:
                    raise PermissionDenied(f"Learner {learner.email} is not in your team")
                elif user.role == 'ADMIN' and learner.organization != user.organization:
                    raise PermissionDenied(f"Learner {learner.email} is not in your organization")
            
            # Create assignments
            assignments = []
            for learner in learners:
                assignment = Assignment(
                    course=course,
                    learner=learner,
                    assigned_by=user,
                    due_date=due_date,
                    completion_rule=serializer.validated_data.get('completion_rule', 'ALL_MODULES'),
                    completion_threshold=serializer.validated_data.get('completion_threshold', 100.0)
                )
                assignments.append(assignment)
            
            Assignment.objects.bulk_create(assignments, ignore_conflicts=True)
            
            # Audit log
            AuditLog.log(
                actor=user,
                action='ASSIGNMENT_CREATED',
                obj=course,
                metadata={
                    'course_title': course.title,
                    'learner_count': len(assignments),
                    'due_date': due_date.isoformat(),
                    'bulk_assignment': True
                },
                request=request
            )
            
            return Response({'message': f'Assigned course to {len(assignments)} learners'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def update_progress(self, request, pk=None):
        """Learner-only progress updates"""
        assignment = self.get_object()
        
        # Strict permission: only learners can update their own progress
        if request.user != assignment.learner:
            raise PermissionDenied("You can only update your own progress")
        
        module_id = request.data.get('module_id')
        progress_percent = float(request.data.get('progress_percent', 0))
        time_spent = int(request.data.get('time_spent_seconds', 0))
        last_position = request.data.get('last_position')
        completed = request.data.get('completed', False)
        
        if not module_id:
            return Response({'error': 'module_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            # Update or create progress record
            progress, created = AssignmentProgress.objects.update_or_create(
                assignment=assignment,
                module_id=module_id,
                defaults={
                    'progress_percent': progress_percent,
                    'time_spent_seconds': models.F('time_spent_seconds') + time_spent,
                    'last_position': last_position,
                    'completed': completed
                }
            )
            
            # Refresh from DB to get updated time_spent
            progress.refresh_from_db()
            
            # Audit log
            AuditLog.log(
                actor=request.user,
                action='PROGRESS_UPDATED',
                obj=assignment,
                metadata={
                    'module_id': str(module_id),
                    'progress_percent': progress_percent,
                    'completed': completed,
                    'course_title': assignment.course.title
                },
                request=request
            )
        
        return Response({
            'assignment': AssignmentSerializer(assignment).data,
            'progress': AssignmentProgressSerializer(progress).data,
            'completion_percentage': assignment.completion_percentage
        })

    @action(detail=True, methods=['post'])
    def reopen(self, request, pk=None):
        """Reopen completed assignment"""
        assignment = self.get_object()
        user = request.user
        
        # Only managers and above can reopen assignments
        if user.role not in ['SUPER_ADMIN', 'ADMIN', 'MANAGER']:
            raise PermissionDenied("You don't have permission to reopen assignments")
        
        # Scope check
        if user.role == 'MANAGER' and assignment.learner.team != user.team:
            raise PermissionDenied("You can only reopen assignments for your team")
        elif user.role == 'ADMIN' and assignment.learner.organization != user.organization:
            raise PermissionDenied("You can only reopen assignments in your organization")
        
        assignment.reopen()
        
        # Audit log
        AuditLog.log(
            actor=user,
            action='UPDATE',
            obj=assignment,
            metadata={
                'action': 'reopened',
                'course_title': assignment.course.title,
                'learner_email': assignment.learner.email
            },
            request=request
        )
        
        return Response({'message': 'Assignment reopened successfully'})