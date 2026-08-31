from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AdminUserDetailAPIView,
    AdminUserListAPIView,
    ChangePasswordAPIView,
    LoginAPIView,
    LogoutAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    ProfileAPIView,
    RegisterAPIView,
    ResendVerificationAPIView,
    VerifyEmailAPIView,
    UpdateProfileAPIView,
    GoogleAuthAPIView,
    UserDashboardAPIView,
)

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='auth-register'),
    path('login/', LoginAPIView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutAPIView.as_view(), name='auth-logout'),
    path('verify-email/<str:token>/', VerifyEmailAPIView.as_view(), name='auth-verify-email'),
    path('resend-verification/', ResendVerificationAPIView.as_view(), name='auth-resend-verification'),
    path('password-reset/request/', PasswordResetRequestAPIView.as_view(), name='auth-password-reset-request'),
    path('password-reset/confirm/', PasswordResetConfirmAPIView.as_view(), name='auth-password-reset-confirm'),
    path('profile/', ProfileAPIView.as_view(), name='auth-profile'),
    path('profile/update/', UpdateProfileAPIView.as_view(), name='auth-profile-update'),
    path('change-password/', ChangePasswordAPIView.as_view(), name='auth-change-password'),
    path('google/', GoogleAuthAPIView.as_view(), name='auth-google'),
    path('users/', AdminUserListAPIView.as_view(), name='auth-user-list'),
    path('users/<int:pk>/', AdminUserDetailAPIView.as_view(), name='auth-user-detail'),

    path('dashboard/user/', UserDashboardAPIView.as_view(), name='user-dashboard'),
]
