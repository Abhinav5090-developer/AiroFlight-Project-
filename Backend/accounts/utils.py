import secrets

from django.utils import timezone
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.core.cache import cache


# Registration OTP

def generate_otp(user):

    otp = str(secrets.randbelow(900000) + 100000)

    cache.set(
        f"registration_otp:{user.id}",
        {
            "otp": make_password(otp),
            "attempts": 0,
            "created_at": timezone.now(),
        },
        timeout=300
    )

    return otp


# Cancel registration OTP

def cancel_otp(user):

    cache.delete(f"registration_otp:{user.id}")


# Send registration OTP

def send_otp_email(user):

    otp = generate_otp(user)

    send_mail(
        subject="Airo Email Verification",
        message=f"Your verification OTP is {otp}. It expires in 5 minutes.",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False
    )


# Generate password reset OTP

def generate_password_reset_otp(user):

    otp = str(secrets.randbelow(900000) + 100000)

    cache.set(
        f"password_reset_otp:{user.id}",
        {
            "otp": make_password(otp),
            "attempts": 0,
            "created_at": timezone.now(),
        },
        timeout=300
    )

    cache.delete(f"password_reset_token:{user.id}")

    return otp


# Send password reset OTP

def send_password_reset_otp(user):

    otp = generate_password_reset_otp(user)

    send_mail(
        subject="Airo Password Reset",
        message=f"Your password reset OTP is {otp}. It expires in 5 minutes.",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False
    )


# Generate email change OTP

def generate_email_change_otp(user, new_email):

    otp = str(secrets.randbelow(900000) + 100000)

    cache.set(
        f"email_change_otp:{user.id}",
        {
            "new_email": new_email,
            "otp": make_password(otp),
            "attempts": 0,
            "created_at": timezone.now(),
        },
        timeout=300
    )

    return otp


# Send email change OTP

def send_email_change_otp(user, new_email):

    otp = generate_email_change_otp(user, new_email)

    send_mail(
        subject="Airo Email Change Verification",
        message=f"Your verification OTP is {otp}. Valid for 5 minutes.",
        from_email=None,
        recipient_list=[new_email],
        fail_silently=False
    )