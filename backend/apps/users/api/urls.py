from django.urls import path
from .views import (
    LoginView,
    MeView,
    LogoutView,
    RefreshView,
    UserListCreateView,
    UserDetailView,
    UserDeactivateView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    AvatarUploadView,
)

urlpatterns = [
    path('login/', LoginView.as_view()),
    path('me/', MeView.as_view()),
    path('me/avatar/', AvatarUploadView.as_view()),
    path('logout/', LogoutView.as_view()),
    path('refresh/', RefreshView.as_view()),
    path('password-reset/', PasswordResetRequestView.as_view()),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view()),
    path('users/', UserListCreateView.as_view()),
    path('users/<uuid:pk>/', UserDetailView.as_view()),
    path('users/<uuid:pk>/deactivate/', UserDeactivateView.as_view()),
]
