from django.urls import path
from . import views

urlpatterns = [
    path('', views.ReportListCreateView.as_view(), name='report-list-create'),
    path('<uuid:report_id>/download/', views.download_report, name='report-download'),
]