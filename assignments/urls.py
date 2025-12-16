from django.urls import path
from . import views

urlpatterns = [
    path('', views.AssignmentListCreateView.as_view(), name='assignment-list-create'),
    path('bulk-assign/', views.bulk_assign, name='bulk-assign'),
    path('<int:assignment_id>/progress/', views.update_progress, name='update-progress'),
]