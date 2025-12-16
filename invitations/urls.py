from django.urls import path
from . import views

urlpatterns = [
    path('', views.InvitationListCreateView.as_view(), name='invitation-list-create'),
    path('accept/', views.accept_invitation, name='accept-invitation'),
]