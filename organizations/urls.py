from django.urls import path
from . import views

urlpatterns = [
    path('teams/', views.TeamListCreateView.as_view(), name='team-list-create'),
]