from rest_framework import serializers
from .models import Assignment, AssignmentProgress
from accounts.models import User
from courses.models import Course

class AssignmentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssignmentProgress
        fields = ['id', 'module_id', 'progress_percent', 'time_spent_seconds', 
                 'last_position', 'completed', 'completed_at', 'updated_at']
        read_only_fields = ['id', 'completed_at', 'updated_at']

class AssignmentSerializer(serializers.ModelSerializer):
    learner_name = serializers.CharField(source='learner.full_name', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    assigned_by_name = serializers.CharField(source='assigned_by.full_name', read_only=True)
    completion_percentage = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    progress_records = AssignmentProgressSerializer(many=True, read_only=True)

    class Meta:
        model = Assignment
        fields = ['id', 'course', 'course_title', 'learner', 'learner_name', 
                 'assigned_by', 'assigned_by_name', 'due_date', 'status', 
                 'completion_rule', 'completion_threshold', 'completion_percentage', 
                 'is_overdue', 'started_at', 'completed_at', 'reopened_at', 
                 'created_at', 'progress_records']
        read_only_fields = ['id', 'assigned_by', 'started_at', 'completed_at', 
                           'reopened_at', 'created_at']

class BulkAssignmentSerializer(serializers.Serializer):
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
    learner_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    due_date = serializers.DateTimeField()
    completion_rule = serializers.ChoiceField(
        choices=Assignment.COMPLETION_RULE_CHOICES,
        default='ALL_MODULES'
    )
    completion_threshold = serializers.FloatField(default=100.0, min_value=0, max_value=100)

    def validate_learner_ids(self, value):
        learners = User.objects.filter(id__in=value, role='LEARNER')
        if len(learners) != len(value):
            raise serializers.ValidationError("Some learner IDs are invalid")
        return value