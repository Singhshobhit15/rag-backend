from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from courses.views import CourseViewSet, CourseModuleViewSet
from assignments.views import AssignmentViewSet
from invitations.views import InvitationViewSet, accept_invitation
from reports.views import ReportViewSet

router = DefaultRouter()
router.register(r'courses', CourseViewSet, basename='course')
router.register(r'assignments', AssignmentViewSet, basename='assignment')
router.register(r'invitations', InvitationViewSet, basename='invitation')
router.register(r'reports', ReportViewSet, basename='report')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/auth/', include('accounts.urls')),
    path('api/invitations/accept/', accept_invitation, name='accept-invitation'),
]