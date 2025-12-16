from django.urls import path
from . import views

urlpatterns = [
    path('', views.ResourceListCreateView.as_view(), name='resource-list-create'),
    path('course/<int:course_id>/', views.ResourceListCreateView.as_view(), name='course-resource-list'),
    path('presigned-url/', views.get_presigned_url, name='presigned-url'),
    path('<uuid:resource_id>/download/', views.get_download_url, name='resource-download'),
]