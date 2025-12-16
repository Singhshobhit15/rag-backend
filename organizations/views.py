from rest_framework import generics
from accounts.permissions import IsAdmin
from .models import Team
from .serializers import TeamSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        return Team.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)