from rest_framework import serializers
from .models import Team

class TeamSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    full_path = serializers.ReadOnlyField()

    class Meta:
        model = Team
        fields = ['id', 'name', 'description', 'parent', 'created_by', 'created_by_name', 
                 'full_path', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']