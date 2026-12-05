from rest_framework import generics, status
from rest_framework.permissions import IsAdminUser, AllowAny,IsAuthenticated
from rest_framework.filters import SearchFilter
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework_simplejwt.tokens import RefreshToken


from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError



from .utils import send_otp_email, send_password_reset_otp,send_email_change_otp
from .models import EmailOTP, PasswordResetOTP,EmailChangeOTP
from .models import UserProfile,Address
from .pagination import UserPagination
from .permissions import IsActiveCustomer


from .serializers import (
    UserSerializer,
    RegisterSerializer,
    VerifyOTPSerializer,
    ResendOTPSerializer,
    CustomerLoginSerializer,
    ForgotPasswordSerializer,
    VerifyResetOTPSerializer,
    ResetPasswordSerializer,
    UserProfileSerializer,
    EditProfileSerializer,
    ProfileImageSerializer,
    ChangePasswordSerializer,
    ChangeEmailSerializer,
    VerifyEmailChangeSerializer,
    AddressSerializer
)



import secrets

User = get_user_model()


class UserListView(generics.ListAPIView):

    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    pagination_class = UserPagination

    filter_backends = [SearchFilter]
    search_fields = ['username', 'email', 'first_name'] 
    
    
# block and unblock
    
class BlockUnblockUserView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):

        user = get_object_or_404(
            User,
            pk=pk,
            is_superuser=False,
            is_staff=False
        )

        is_active = request.data.get('is_active')

        if not isinstance(is_active, bool):
            return Response(
                {"message": "is_active must be true or false"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.is_active = is_active
        user.save(update_fields=['is_active'])

        return Response({
            "message": "User status updated successfully",
            "username": user.username,
            "is_active": user.is_active
        })
        
class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'
    
    def perform_create(self,serializer):
        user = serializer.save()
        send_otp_email(user)


class VerifyOTPView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'verify_otp'

    @transaction.atomic
    def post(self, request):

        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']

        error_message = {
            "message": "Invalid or expired OTP."
        }

        user = User.objects.select_for_update().filter(
            email__iexact=email,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=False
        ).first()

        if not user:
            return Response(error_message, status=400)

        email_otp = EmailOTP.objects.filter(
            user=user
        ).first()

        if not email_otp:
            return Response(error_message, status=400)

        if email_otp.is_expired() or email_otp.is_verified:
            return Response(error_message, status=400)

        if email_otp.attempts >= 5:
            return Response({
                "message": "Request a new OTP."
            }, status=400)

        if not check_password(otp, email_otp.otp):

            email_otp.attempts += 1
            email_otp.save(update_fields=['attempts'])

            return Response(error_message, status=400)

        email_otp.is_verified = True
        email_otp.save(update_fields=['is_verified'])

        user.is_active = True
        user.save(update_fields=['is_active'])

        profile = user.profile
        profile.email_verified = True
        profile.save(update_fields=['email_verified'])
        
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Email verified successfully.",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }, status=200)
    
class ResendOTPView(APIView):
    
    
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes =[ScopedRateThrottle]
    throttle_scope = "resend_otp"
    
    @transaction.atomic
    def post(self,request):
        serializer = ResendOTPSerializer(data = request.data)
        serializer.is_valid(raise_exception = True)
        
        email = serializer.validated_data['email']
        
        user = User.objects.select_for_update().filter(
            email__iexact = email
        ).first()
        
        message={
            "message":"If eligible, a new OTP will be sent."
        }
        
        if not user or user.profile.email_verified:
            return Response(message)
        
        old_otp = EmailOTP.objects.filter(user = user).first()
        
        if old_otp and timezone.now()<old_otp.created_at + timedelta(seconds = 60):
            return Response(message)
        
        send_otp_email(user)

        return Response(message)
    
class CustomerLoginView(TokenObtainPairView):
    serializer_class = CustomerLoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'customer_login'
    
class ForgotPasswordView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'forgot_password'

    @transaction.atomic
    def post(self, request):

        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']

        message = {
            "message": "If eligible, a password reset OTP will be sent."
        }

        user = User.objects.select_for_update().filter(
            email__iexact=email,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        ).first()

        if not user:
            return Response(message)

        old_otp = PasswordResetOTP.objects.filter(
            user=user
        ).first()

        if old_otp and timezone.now() < old_otp.created_at + timedelta(seconds=60):
            return Response(message)

        send_password_reset_otp(user)

        return Response(message, status=status.HTTP_200_OK)
    

class VerifyResetOTPView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'verify_reset_otp'

    @transaction.atomic
    def post(self, request):

        serializer = VerifyResetOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']

        error_message = {
            "message": "Invalid or expired OTP."
        }

        user = User.objects.select_for_update().filter(
            email__iexact=email,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        ).first()

        if not user:
            return Response(error_message, status=400)

        reset_otp = PasswordResetOTP.objects.filter(
            user=user
        ).first()

        if not reset_otp:
            return Response(error_message, status=400)

        if reset_otp.is_expired() or reset_otp.is_verified:
            return Response(error_message, status=400)

        if reset_otp.attempts >= 5:
            return Response(
                {"message": "Request a new OTP."},
                status=400
            )

        if not check_password(otp, reset_otp.otp):

            reset_otp.attempts += 1
            reset_otp.save(update_fields=['attempts'])

            return Response(error_message, status=400)

        reset_token = secrets.token_urlsafe(32)

        reset_otp.is_verified = True
        reset_otp.reset_token_hash = make_password(reset_token)

        reset_otp.reset_token_expires_at = (
            timezone.now() + timedelta(minutes=5)
        )

        reset_otp.save()

        return Response({
            "message": "OTP verified successfully.",
            "reset_token": reset_token
        }, status=200)
        
class ResetPasswordView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'reset_password'

    @transaction.atomic
    def post(self, request):

        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        reset_token = serializer.validated_data['reset_token']
        new_password = serializer.validated_data['new_password']

        error_message = {
            "message": "Invalid or expired reset token."
        }

        user = User.objects.select_for_update().filter(
            email__iexact=email,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        ).first()

        if not user:
            return Response(error_message, status=400)

        reset_otp = PasswordResetOTP.objects.filter(
            user=user
        ).first()

        if not reset_otp or not reset_otp.is_verified:
            return Response(error_message, status=400)

        if not reset_otp.reset_token_expires_at:
            return Response(error_message, status=400)

        if timezone.now() >= reset_otp.reset_token_expires_at:
            return Response(error_message, status=400)

        if not check_password(reset_token, reset_otp.reset_token_hash):
            return Response(error_message, status=400)

        try:
            validate_password(new_password, user=user)
        except ValidationError as error:
            return Response(
                {"new_password": error.messages},
                status=400
            )

        user.set_password(new_password)
        user.save(update_fields=['password'])

        reset_otp.delete()

        return Response({
            "message": "Password reset successfully."
        }, status=200)
        
class UserProfileView(generics.RetrieveAPIView):

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):

        return get_object_or_404(
            UserProfile,
            user=self.request.user,
            email_verified=True,
            user__is_active=True,
            user__is_staff=False,
            user__is_superuser=False
        )
        
class EditProfileView(generics.UpdateAPIView):

    serializer_class = EditProfileSerializer
    permission_classes = [IsAuthenticated]

    http_method_names = ['patch', 'options']

    def get_object(self):

        return get_object_or_404(
            UserProfile,
            user=self.request.user,
            email_verified=True,
            user__is_active=True,
            user__is_staff=False,
            user__is_superuser=False
        )
        
class ProfileImageView(generics.UpdateAPIView):

    serializer_class = ProfileImageSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    http_method_names = ['patch', 'options']

    def get_object(self):

        return get_object_or_404(
            UserProfile,
            user=self.request.user,
            email_verified=True,
            user__is_active=True,
            user__is_staff=False,
            user__is_superuser=False
        )
class ChangePasswordView(APIView):

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'change_password'

    @transaction.atomic
    def post(self, request):

        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = get_object_or_404(
            User.objects.select_for_update(),
            pk=request.user.pk,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        )

        old_password = serializer.validated_data['old_password']
        new_password = serializer.validated_data['new_password']

        if not user.check_password(old_password):
            return Response({
                "message": "Incorrect current password."
            }, status=400)

        try:
            validate_password(new_password, user=user)

        except ValidationError as error:
            return Response({
                "new_password": error.messages
            }, status=400)

        user.set_password(new_password)
        user.save(update_fields=['password'])

        PasswordResetOTP.objects.filter(user=user).delete()

        return Response({
            "message": "Password changed successfully."
        }, status=200)
        
class ChangeEmailView(APIView):

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'change_email'

    @transaction.atomic
    def post(self, request):

        user = get_object_or_404(
            User.objects.select_for_update(),
            pk=request.user.pk,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        )

        serializer = ChangeEmailSerializer(
            data=request.data,
            context={'request': request}
        )

        serializer.is_valid(raise_exception=True)

        new_email = serializer.validated_data['new_email']

        old_otp = EmailChangeOTP.objects.filter(
            user=user
        ).first()

        if old_otp and timezone.now() < (
            old_otp.created_at + timedelta(seconds=60)
        ):
            return Response({
                "message": "Please wait before requesting another OTP."
            }, status=429)

        send_email_change_otp(user, new_email)

        return Response({
            "message": "OTP sent to your new email address."
        }, status=200)

class VerifyEmailChangeView(APIView):

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "verify_email_change"

    @transaction.atomic
    def post(self, request):

        serializer = VerifyEmailChangeSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        otp = serializer.validated_data['otp']

        user = get_object_or_404(
            User.objects.select_for_update(),
            pk=request.user.pk,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__email_verified=True
        )

        email_otp = EmailChangeOTP.objects.filter(
            user=user
        ).first()

        error_message = {
            "message": "Invalid or expired OTP."
        }

        if not email_otp:
            return Response(error_message, status=400)

        if timezone.now() >= email_otp.expires_at:
            return Response(error_message, status=400)

        if email_otp.is_verified:
            return Response(error_message, status=400)

        if email_otp.attempts >= 5:
            return Response({
                "message": "Request a new OTP."
            }, status=400)

        if not check_password(otp, email_otp.otp):

            email_otp.attempts += 1
            email_otp.save(update_fields=['attempts'])

            return Response(error_message, status=400)

        if User.objects.filter(
            email__iexact=email_otp.new_email
        ).exclude(pk=user.pk).exists():

            return Response({
                "message": "Email already registered."
            }, status=400)

        user.email = email_otp.new_email
        user.save(update_fields=['email'])

        email_otp.delete()

        PasswordResetOTP.objects.filter(user=user).delete()

        return Response({
            "message": "Email changed successfully.",
            "email": user.email
        }, status=200)
    
class AddressListCreateView(generics.ListCreateAPIView):

    serializer_class = AddressSerializer
    permission_classes = [IsActiveCustomer]
    pagination_class = None

    def get_queryset(self):

        return Address.objects.filter(
            user=self.request.user
        ).order_by('-is_default', '-id')

    @transaction.atomic
    def perform_create(self, serializer):

        user = User.objects.select_for_update().get(
            pk=self.request.user.pk
        )

        has_address = Address.objects.filter(
            user=user
        ).exists()

        if not has_address:

            serializer.save(
                user=user,
                is_default=True
            )

        else:

            serializer.save(user=user)

class AddressDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = AddressSerializer
    permission_classes = [IsActiveCustomer]

    http_method_names = [
        'get',
        'patch',
        'delete',
        'options'
    ]

    def get_queryset(self):

        return Address.objects.filter(
            user=self.request.user
        )

    @transaction.atomic
    def perform_update(self, serializer):

        User.objects.select_for_update().get(
            pk=self.request.user.pk
        )

        serializer.save()

        addresses = self.get_queryset()

        if not addresses.filter(is_default=True).exists():

            address = addresses.order_by('id').first()

            if address:
                address.is_default = True
                address.save()

    @transaction.atomic
    def perform_destroy(self, instance):

        User.objects.select_for_update().get(
            pk=self.request.user.pk
        )

        instance.delete()

        addresses = self.get_queryset()

        if not addresses.filter(is_default=True).exists():

            next_address = addresses.order_by('id').first()

            if next_address:

                next_address.is_default = True

                next_address.save()


class SetDefaultAddressView(APIView):

    permission_classes = [IsActiveCustomer]

    @transaction.atomic
    def patch(self, request, pk):

        User.objects.select_for_update().get(
            pk=request.user.pk
        )

        address = get_object_or_404(
            Address,
            pk=pk,
            user=request.user
        )

        address.is_default = True
        address.save()

        return Response({
            "message": "Default address updated successfully.",
            "address_id": address.pk
        }, status=status.HTTP_200_OK)
