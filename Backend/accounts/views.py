import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils.crypto import salted_hmac, constant_time_compare
from django.utils.decorators import method_decorator

from requests.exceptions import RequestException

from rest_framework import generics, status
from rest_framework.permissions import (
    IsAdminUser,
    AllowAny,
    IsAuthenticated,
)
from rest_framework.filters import SearchFilter
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import ValidationError as APIValidationError

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken,
)


from .utils import (
    send_otp_email,
    send_password_reset_otp,
    send_email_change_otp,
)

from .models import UserProfile, Address, PasswordChangeOTP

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
    VerifyPasswordChangeSerializer,
    ChangeEmailSerializer,
    VerifyEmailChangeSerializer,
    AddressSerializer,
)

User = get_user_model()


# User list
class UserListView(generics.ListAPIView):

    queryset = User.objects.all().order_by("-date_joined")

    serializer_class = UserSerializer

    permission_classes = [IsAdminUser]

    pagination_class = UserPagination

    filter_backends = [SearchFilter]

    search_fields = ["username", "email", "first_name"]


# Block and unblock user
class BlockUnblockUserView(APIView):

    permission_classes = [IsAdminUser]

    def patch(self, request, pk):

        user = get_object_or_404(User, pk=pk, is_superuser=False, is_staff=False)

        is_active = request.data.get("is_active")

        if not isinstance(is_active, bool):

            return Response(
                {"message": "is_active must be true or false"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_active = is_active

        user.save(update_fields=["is_active"])

        return Response(
            {
                "message": "User status updated successfully",
                "username": user.username,
                "is_active": user.is_active,
            }
        )


# Customer registration
class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "register"

    def perform_create(self, serializer):

        user = serializer.save()

        send_otp_email(user)


# Registration OTP verification
class VerifyOTPView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "verify_otp"

    @transaction.atomic
    def post(self, request):

        serializer = VerifyOTPSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        otp = serializer.validated_data["otp"]

        error_message = {"message": "Invalid or expired OTP."}

        user = (
            User.objects.select_for_update()
            .filter(
                email__iexact=email,
                is_staff=False,
                is_superuser=False,
                profile__email_verified=False,
            )
            .first()
        )

        if not user:
            return Response(error_message, status=400)

        cache_key = f"registration_otp:{user.id}"

        email_otp = cache.get(cache_key)

        if not email_otp:
            return Response(error_message, status=400)

        expires_at = email_otp["created_at"] + timedelta(minutes=5)

        remaining_time = (expires_at - timezone.now()).total_seconds()

        if remaining_time <= 0:

            cache.delete(cache_key)

            return Response(error_message, status=400)

        if email_otp["attempts"] >= 5:

            return Response({"message": "Request a new OTP."}, status=400)

        if not check_password(otp, email_otp["otp"]):

            email_otp["attempts"] += 1

            cache.set(cache_key, email_otp, timeout=remaining_time)

            return Response(error_message, status=400)

        user.is_active = True

        user.save(update_fields=["is_active"])

        profile = user.profile

        profile.email_verified = True

        profile.save(update_fields=["email_verified"])

        refresh = RefreshToken.for_user(user)

        transaction.on_commit(lambda: cache.delete(cache_key))

        return Response(
            {
                "message": "Email verified successfully.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=200,
        )


# Resend registration OTP
class ResendOTPView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "resend_otp"

    @transaction.atomic
    def post(self, request):

        serializer = ResendOTPSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        user = (
            User.objects.select_for_update()
            .filter(
                email__iexact=email,
                is_staff=False,
                is_superuser=False,
                profile__email_verified=False,
            )
            .first()
        )

        message = {"message": "If eligible, a new OTP will be sent."}

        if not user:
            return Response(message, status=200)

        cache_key = f"registration_otp:{user.id}"

        old_otp = cache.get(cache_key)

        if old_otp:

            elapsed_time = (timezone.now() - old_otp["created_at"]).total_seconds()

            if elapsed_time < 60:
                return Response(message, status=200)

        send_otp_email(user)

        return Response(message, status=200)


# Customer login
class CustomerLoginView(TokenObtainPairView):

    serializer_class = CustomerLoginSerializer

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "customer_login"


# Forgot password
class ForgotPasswordView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    @transaction.atomic
    def post(self, request):

        serializer = ForgotPasswordSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        message = {"message": "If eligible, a password reset OTP will be sent."}

        user = (
            User.objects.select_for_update()
            .filter(
                email__iexact=email,
                is_active=True,
                is_staff=False,
                is_superuser=False,
                profile__email_verified=True,
            )
            .first()
        )

        if not user:
            return Response(message, status=200)

        cache_key = f"password_reset_otp:{user.id}"

        old_otp = cache.get(cache_key)

        if old_otp:

            elapsed_time = (timezone.now() - old_otp["created_at"]).total_seconds()

            if elapsed_time < 60:
                return Response(message, status=200)

        send_password_reset_otp(user)

        return Response(message, status=200)


# Verify password reset OTP
class VerifyResetOTPView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "verify_otp"

    @transaction.atomic
    def post(self, request):

        serializer = VerifyResetOTPSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        otp = serializer.validated_data["otp"]

        error_message = {"message": "Invalid or expired OTP."}

        user = (
            User.objects.select_for_update()
            .filter(
                email__iexact=email,
                is_active=True,
                is_staff=False,
                is_superuser=False,
                profile__email_verified=True,
            )
            .first()
        )

        if not user:
            return Response(error_message, status=400)

        cache_key = f"password_reset_otp:{user.id}"

        otp_record = cache.get(cache_key)

        if not otp_record:
            return Response(error_message, status=400)

        expires_at = otp_record["created_at"] + timedelta(minutes=5)

        remaining_time = (expires_at - timezone.now()).total_seconds()

        if remaining_time <= 0:

            cache.delete(cache_key)

            return Response(error_message, status=400)

        if otp_record["attempts"] >= 5:

            return Response({"message": "Request a new OTP."}, status=400)

        if not check_password(otp, otp_record["otp"]):

            otp_record["attempts"] += 1

            cache.set(cache_key, otp_record, timeout=remaining_time)

            return Response(error_message, status=400)

        reset_token = secrets.token_urlsafe(32)

        cache.set(
            f"password_reset_token:{user.id}",
            {"token_hash": make_password(reset_token)},
            timeout=300,
        )

        cache.delete(cache_key)

        return Response(
            {"message": "OTP verified successfully.", "reset_token": reset_token},
            status=200,
        )


# Reset forgotten password
class ResetPasswordView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    @transaction.atomic
    def post(self, request):

        serializer = ResetPasswordSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        reset_token = serializer.validated_data["reset_token"]

        password = serializer.validated_data["password"]

        error_message = {"message": "Invalid or expired reset token."}

        user = (
            User.objects.select_for_update()
            .filter(
                email__iexact=email,
                is_active=True,
                is_staff=False,
                is_superuser=False,
                profile__email_verified=True,
            )
            .first()
        )

        if not user:
            return Response(error_message, status=400)

        cache_key = f"password_reset_token:{user.id}"

        token_record = cache.get(cache_key)

        if not token_record:
            return Response(error_message, status=400)

        if not check_password(reset_token, token_record["token_hash"]):
            return Response(error_message, status=400)

        try:

            validate_password(password, user=user)

        except ValidationError as error:

            return Response({"password": error.messages}, status=400)

        user.set_password(password)

        user.save(update_fields=["password"])

        cache.delete(cache_key)

        return Response({"message": "Password reset successfully."}, status=200)


# Customer profile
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
            user__is_superuser=False,
        )


# Edit customer profile
class EditProfileView(generics.UpdateAPIView):

    serializer_class = EditProfileSerializer

    permission_classes = [IsAuthenticated]

    http_method_names = ["patch", "options"]

    def get_object(self):

        return get_object_or_404(
            UserProfile,
            user=self.request.user,
            email_verified=True,
            user__is_active=True,
            user__is_staff=False,
            user__is_superuser=False,
        )


# Update profile image
class ProfileImageView(generics.UpdateAPIView):

    serializer_class = ProfileImageSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [MultiPartParser, FormParser]

    http_method_names = ["patch", "options"]

    def get_object(self):

        return get_object_or_404(
            UserProfile,
            user=self.request.user,
            email_verified=True,
            user__is_active=True,
            user__is_staff=False,
            user__is_superuser=False,
        )


# Password change helper functions
def get_password_change_user(request):

    return get_object_or_404(
        User.objects.select_for_update(),
        pk=request.user.pk,
        is_active=True,
        is_staff=False,
        is_superuser=False,
        profile__email_verified=True,
    )


def validate_change_password(user, data):

    old_password = data["old_password"]

    new_password = data["new_password"]

    if not user.check_password(old_password):

        raise APIValidationError({"old_password": "Incorrect current password."})

    if new_password != data["confirm_password"]:

        raise APIValidationError({"confirm_password": "Passwords do not match."})

    if old_password == new_password:

        raise APIValidationError({"new_password": "New password must be different."})

    try:

        validate_password(new_password, user=user)

    except ValidationError as error:

        raise APIValidationError({"new_password": error.messages}) from error

    return new_password


def password_change_fingerprint(user, new_password):

    return salted_hmac(
        "airoflight.password-change",
        user.get_session_auth_hash() + ":" + new_password,
        algorithm="sha256",
    ).hexdigest()


# Request password change OTP
@method_decorator(transaction.non_atomic_requests, name="dispatch")
class ChangePasswordView(APIView):

    permission_classes = [IsAuthenticated]

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "change_password"

    def post(self, request):

        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        with transaction.atomic():

            user = get_password_change_user(request)

            new_password = validate_change_password(user, serializer.validated_data)

            if not user.email:

                raise APIValidationError("Email address is missing.")

            now = timezone.now()

            existing = PasswordChangeOTP.objects.filter(user=user).first()

            if existing and existing.requested_at > now - timedelta(seconds=60):

                return Response(
                    {"message": "Please wait before requesting another OTP."},
                    status=429,
                )

            otp = f"{secrets.randbelow(1000000):06d}"

            otp_hash = make_password(otp)

            notification, _ = PasswordChangeOTP.objects.update_or_create(
                user=user,
                defaults={
                    "email": user.email,
                    "otp_hash": otp_hash,
                    "password_fingerprint": (
                        password_change_fingerprint(user, new_password)
                    ),
                    "expires_at": now + timedelta(minutes=5),
                    "requested_at": now,
                    "attempts": 0,
                    "used_at": None,
                },
            )

        try:

            sent = send_mail(
                subject="AiroFlight - Password Change OTP",
                message=(
                    f"Your password change OTP is {otp}.\n\n"
                    "This OTP expires in 5 minutes.\n"
                    "Do not share this OTP with anyone."
                ),
                from_email=None,
                recipient_list=[notification.email],
                fail_silently=False,
            )

            if sent != 1:

                raise RuntimeError("Email not accepted.")

        except (RequestException, RuntimeError, OSError, ValueError, KeyError):

            PasswordChangeOTP.objects.filter(
                pk=notification.pk, otp_hash=otp_hash, used_at__isnull=True
            ).update(expires_at=timezone.now())

            return Response({"message": "Unable to send OTP."}, status=503)

        return Response(
            {"message": "OTP sent to your registered email.", "expires_in": 300},
            status=200,
        )


# Verify OTP and change password
class VerifyPasswordChangeView(APIView):

    permission_classes = [IsAuthenticated]

    throttle_classes = [ScopedRateThrottle]

    throttle_scope = "verify_password_change"

    @transaction.atomic
    def post(self, request):

        print("PASSWORD VERIFY VIEW REACHED", flush=True)

        serializer = VerifyPasswordChangeSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        user = get_password_change_user(request)
        print("REQUEST USER ID:", request.user.pk, flush=True)
        print("VERIFICATION USER ID:", user.pk, flush=True)

        new_password = validate_change_password(user, serializer.validated_data)

        otp = serializer.validated_data["otp"]

        notification = (
            PasswordChangeOTP.objects.select_for_update().filter(user=user).first()
        )
        print("OTP RECORD FOUND:", notification is not None, flush=True)
        # temporary if condition changed
        if (
            notification is None
            or notification.used_at is not None
            or notification.expires_at <= timezone.now()
            or notification.email != user.email
        ):
            return Response({"message": "Invalid or expired OTP."}, status=400)

        if notification.attempts >= 5:
            return Response({"message": "Request a new OTP."}, status=400)

        fingerprint = password_change_fingerprint(user, new_password)

        if not constant_time_compare(notification.password_fingerprint, fingerprint):

            return Response(
                {"message": "Password change request does not match."}, status=400
            )

        if not check_password(otp, notification.otp_hash):

            notification.attempts += 1

            notification.save(update_fields=["attempts"])

            return Response({"message": "Incorrect OTP."}, status=400)

        user.set_password(new_password)


        user.save(update_fields=["password"])

# Blacklist all outstanding refresh tokens
        tokens = OutstandingToken.objects.filter(user=user, expires_at__gt=timezone.now())

        for token in tokens:
            BlacklistedToken.objects.get_or_create(token=token)

        notification.used_at = timezone.now()

        notification.save(update_fields=["used_at"])


# Request email change
class ChangeEmailView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = ChangeEmailSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        new_email = serializer.validated_data["new_email"].strip().lower()

        user = User.objects.select_for_update().get(pk=request.user.pk)

        if not user.is_active:

            return Response({"message": "Account is inactive."}, status=403)

        if user.email.lower() == new_email:

            return Response({"message": "This is your current email."}, status=400)

        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():

            return Response({"message": "Email already registered."}, status=400)

        cache_key = f"email_change_otp:{user.id}"

        old_otp = cache.get(cache_key)

        if old_otp:

            elapsed_time = (timezone.now() - old_otp["created_at"]).total_seconds()

            if elapsed_time < 60:

                return Response(
                    {"message": "Please wait before requesting another OTP."},
                    status=429,
                )

        send_email_change_otp(user, new_email)

        return Response(
            {"message": "Verification OTP sent to your new email."}, status=200
        )


# Verify email change OTP
class VerifyEmailChangeView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = VerifyEmailChangeSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        otp = serializer.validated_data["otp"]

        error_message = {"message": "Invalid or expired OTP."}

        user = User.objects.select_for_update().get(pk=request.user.pk)

        if not user.is_active:

            return Response({"message": "Account is inactive."}, status=403)

        cache_key = f"email_change_otp:{user.id}"

        otp_record = cache.get(cache_key)

        if not otp_record:
            return Response(error_message, status=400)

        expires_at = otp_record["created_at"] + timedelta(minutes=5)

        remaining_time = (expires_at - timezone.now()).total_seconds()

        if remaining_time <= 0:

            cache.delete(cache_key)

            return Response(error_message, status=400)

        if otp_record["attempts"] >= 5:

            return Response({"message": "Request a new OTP."}, status=400)

        if not check_password(otp, otp_record["otp"]):

            otp_record["attempts"] += 1

            cache.set(cache_key, otp_record, timeout=remaining_time)

            return Response(error_message, status=400)

        new_email = otp_record["new_email"]

        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():

            return Response({"message": "Email already registered."}, status=400)

        user.email = new_email

        user.save(update_fields=["email"])

        profile = user.profile

        profile.email_verified = True

        profile.save(update_fields=["email_verified"])

        cache.delete(f"password_reset_otp:{user.id}")

        cache.delete(f"password_reset_token:{user.id}")

        transaction.on_commit(lambda: cache.delete(cache_key))

        return Response(
            {"message": "Email changed successfully.", "email": user.email}, status=200
        )


# Customer address list and creation
class AddressListCreateView(generics.ListCreateAPIView):

    serializer_class = AddressSerializer

    permission_classes = [IsActiveCustomer]

    pagination_class = None

    def get_queryset(self):

        return Address.objects.filter(user=self.request.user).order_by(
            "-is_default", "-id"
        )

    @transaction.atomic
    def perform_create(self, serializer):

        user = User.objects.select_for_update().get(pk=self.request.user.pk)

        has_address = Address.objects.filter(user=user).exists()

        if not has_address:

            serializer.save(user=user, is_default=True)

        else:

            serializer.save(user=user)


# Address details, update and delete
class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = AddressSerializer

    permission_classes = [IsActiveCustomer]

    http_method_names = ["get", "patch", "delete", "options"]

    def get_queryset(self):

        return Address.objects.filter(user=self.request.user)

    @transaction.atomic
    def perform_update(self, serializer):

        User.objects.select_for_update().get(pk=self.request.user.pk)

        serializer.save()

        addresses = self.get_queryset()

        if not addresses.filter(is_default=True).exists():

            address = addresses.order_by("id").first()

            if address:

                address.is_default = True

                address.save()

    @transaction.atomic
    def perform_destroy(self, instance):

        User.objects.select_for_update().get(pk=self.request.user.pk)

        instance.delete()

        addresses = self.get_queryset()

        if not addresses.filter(is_default=True).exists():

            next_address = addresses.order_by("id").first()

            if next_address:

                next_address.is_default = True

                next_address.save()


# Set default address
class SetDefaultAddressView(APIView):

    permission_classes = [IsActiveCustomer]

    @transaction.atomic
    def patch(self, request, pk):

        User.objects.select_for_update().get(pk=request.user.pk)

        address = get_object_or_404(Address, pk=pk, user=request.user)

        address.is_default = True

        address.save()

        return Response(
            {
                "message": "Default address updated successfully.",
                "address_id": address.pk,
            },
            status=status.HTTP_200_OK,
        )
