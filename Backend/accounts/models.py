from django.db import models
from django.conf import settings
from django.utils import timezone

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken as JWTOutstandingToken,
)

class UserProfile(models.Model):

    objects = models.Manager()

    GENDER_CHOICES = [("male", "Male"), ("female", "Female"), ("other", "Other")]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )

    phone = models.CharField(max_length=15, blank=True)

    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)

    profile_image = models.ImageField(
        upload_to="profile_images/", blank=True, null=True
    )

    email_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.user)


class Address(models.Model):

    objects = models.Manager()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses"
    )

    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    address_line = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_default=True),
                name='unique_default_address_per_user'
            )
        ]

    def save(self, *args, **kwargs):

        if self.is_default:

            Address.objects.filter(
                user=self.user,
                is_default=True
            ).exclude(pk=self.pk).update(
                is_default=False
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return str(self.full_name)
    
class EmailOTP(models.Model):
    
    objects = models.Manager()
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_otp"
    )

    otp = models.CharField(max_length=130)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_verified = models.BooleanField(default=False)
    attempts = models.PositiveIntegerField(default=0)

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def __str__(self):
        return str(self.user)

class PasswordResetOTP(models.Model):

    objects = models.Manager()

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_otp'
    )

    otp = models.CharField(max_length=130)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
    is_verified = models.BooleanField(default=False)

    reset_token_hash = models.CharField(
        max_length=130,
        blank=True
    )

    reset_token_expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def __str__(self):
        return str(self.user)

class EmailChangeOTP(models.Model):
    
    objects = models.Manager()

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='email_change_otp'
    )

    new_email = models.EmailField()

    otp = models.CharField(max_length=128)

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField()

    is_verified = models.BooleanField(default=False)

    attempts = models.PositiveIntegerField(default=0)

    def __str__(self):
        return str(self.new_email)
    
class PasswordChangeOTP(models.Model):

    objects = models.Manager()

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_change_otp"
    )

    email = models.EmailField()

    otp_hash = models.CharField(max_length=255)

    password_fingerprint = models.CharField(max_length=64)

    expires_at = models.DateTimeField()

    requested_at = models.DateTimeField(
        default=timezone.now
    )

    attempts = models.PositiveSmallIntegerField(
        default=0
    )

    used_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Password change OTP {self.pk}"
    
