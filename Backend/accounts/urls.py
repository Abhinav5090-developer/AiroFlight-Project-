from django.urls import path

from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenRefreshView

from .views import BlockUnblockUserView, RegisterView, VerifyOTPView
from .views import ResendOTPView, VerifyResetOTPView
from .views import CustomerLoginView
from .views import ForgotPasswordView
from .views import ResetPasswordView
from .views import UserProfileView
from .views import EditProfileView
from .views import ProfileImageView
from .views import (ChangeEmailView,VerifyEmailChangeView)
from .views import (AddressListCreateView,AddressDetailView,SetDefaultAddressView)

from .views import (
    ChangePasswordView,
    VerifyPasswordChangeView,
)

class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token_refresh'


urlpatterns = [
    path("token/refresh/", ThrottledTokenRefreshView.as_view()),
    path("users/<int:pk>/status/", BlockUnblockUserView.as_view(), name="user-status"),
    path("register/", RegisterView.as_view(), name="customer-register"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify-otp"),
    path("resend-otp/", ResendOTPView.as_view(), name="resend-otp"),
    path("login/", CustomerLoginView.as_view(), name="customer - login"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path('verify-reset-otp/', VerifyResetOTPView.as_view(),name='verify-reset-otp'),
    path('reset-password/',ResetPasswordView.as_view(),name='reset-password'),
    path('profile/',UserProfileView.as_view(),name='user-profile'),
    path('profile/edit/',EditProfileView.as_view(),name='edit-profile'),
    path('profile/image/',ProfileImageView.as_view(), name='profile-image'),
    path('profile/change-password/',ChangePasswordView.as_view(),name='change-password'),
    path('profile/change-email/',ChangeEmailView.as_view(),name='change-email'),
    path('profile/verify-email-change/',VerifyEmailChangeView.as_view(),name='verify-email-change'),
    path('profile/addresses/',AddressListCreateView.as_view(),name='address-list-create'),
    path('profile/addresses/<int:pk>/',AddressDetailView.as_view(),name='address-detail'),
    path('profile/addresses/<int:pk>/set-default/',SetDefaultAddressView.as_view(),name='set-default-address'),
    path("profile/change-password/",ChangePasswordView.as_view(),name='change-passwor'),
    path("profile/verify-password-change/",VerifyPasswordChangeView.as_view(),name='verify-password-change'),
    
    
]
