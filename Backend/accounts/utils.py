import secrets
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from .models import( EmailOTP, PasswordResetOTP,EmailChangeOTP)
from django.core.mail import send_mail

def generate_otp(user, model= EmailOTP):

    otp = str(secrets.randbelow(900000) + 100000)

    model.objects.update_or_create(
        user=user,
        defaults={
            'otp': make_password(otp),
            'created_at':timezone.now(),
            'expires_at': timezone.now() + timedelta(minutes=5),
            'is_verified': False,
            'attempts': 0
        }
    )

    return otp


def cancel_otp(user):

    EmailOTP.objects.filter(
        user=user,
        is_verified=False
    ).delete()
    
def send_otp_email(user):
    otp = generate_otp(user)
    
    send_mail(
        subject = "Airo Email Verification" , 
        message = f"Your verification OTP is {otp}. It expires in 5 minutes",
        from_email = None ,
        recipient_list=[user.email],
        fail_silently = False
        )

def send_password_reset_otp(user):

    otp = generate_otp(user, PasswordResetOTP)

    PasswordResetOTP.objects.filter(user=user).update(
        reset_token_hash='',
        reset_token_expires_at=None
    )

    send_mail(
        subject="Airo Password Reset",
        message=f"Your password reset OTP is {otp}. It expires in 5 minutes.",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False
    )

def generate_email_change_otp(user, new_email):

    otp = str(secrets.randbelow(900000) + 100000)

    EmailChangeOTP.objects.update_or_create(
        user=user,
        defaults={
            'new_email': new_email,
            'otp': make_password(otp),
            'created_at': timezone.now(),
            'expires_at': timezone.now() + timedelta(minutes=5),
            'is_verified': False,
            'attempts': 0
        }
    )

    return otp


def send_email_change_otp(user, new_email):

    otp = generate_email_change_otp(user, new_email)

    send_mail(
        subject="Airo Email Change Verification",
        message=f"Your verification OTP is {otp}. Valid for 5 minutes.",
        from_email=None,
        recipient_list=[new_email],
        fail_silently=False
    )