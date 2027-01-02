"""Booking confirmation emails and notification services."""

import base64
import logging
import os
from django.conf import settings

import requests

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import (
    ValidationError as APIValidationError,
)

from .models import Booking, Payment, BookingEmailNotification
from .tickets import generate_ticket_pdf


logger = logging.getLogger(__name__)


def send_booking_confirmation(booking):

    api_key = os.environ["BREVO_API_KEY"]
    sender_email = os.environ["BREVO_SENDER_EMAIL"].strip()

    recipient_email = (booking.user.email or "").strip()

    if not recipient_email:
        raise ValueError("Customer email is missing.")

    validate_email(sender_email)
    validate_email(recipient_email)

    pdf = generate_ticket_pdf(booking)

    attachment = base64.b64encode(
        pdf.getvalue()
    ).decode("utf-8")

    payload = {
        "sender": {
            "name": "AiroFlight",
            "email": sender_email
        },
        "to": [
            {
                "email": recipient_email
            }
        ],
        "subject": "AiroFlight - Booking Confirmed",
        "textContent": (
            f"Dear {booking.user.first_name or booking.user.username},\n\n"
            f"Your demo flight booking is confirmed.\n"
            f"Booking reference: {booking.reference}\n"
            f"Amount paid: INR {booking.total_price}\n\n"
            "Your demo flight ticket is attached.\n"
            "This ticket is not valid for travel.\n\n"
            "Thank you for choosing AiroFlight."
        ),
        "attachment": [
            {
                "name": f"AiroFlight-{booking.reference}.pdf",
                "content": attachment
            }
        ]
    }

    response = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": api_key,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=15,
        allow_redirects=False
    )

    if response.status_code != 201:

        raise RuntimeError(
            f"Email sending failed: HTTP {response.status_code}"
        )

    try:
        result = response.json()

    except requests.exceptions.JSONDecodeError:
        result = {}

    return result if isinstance(result, dict) else {}


def queue_booking_email(booking):
    
    if not settings.AIRO_ENABLE_BOOKING_EMAILS:
        return None

    if booking.status != Booking.Status.CONFIRMED:
        return None

    if not Payment.objects.filter(
        booking=booking
    ).exists():
        return None

    if not booking.user.is_active:
        return None

    email = (booking.user.email or "").strip()

    try:
        validate_email(email)

    except ValidationError:
        return None

    notification, _ = (
        BookingEmailNotification.objects.get_or_create(
            booking=booking,
            defaults={
                "recipient_email": email
            }
        )
    )

    return notification


def process_booking_email(notification_id):

    if transaction.get_connection().in_atomic_block:

        raise RuntimeError(
            "Email must be sent outside the payment transaction."
        )

    claimed = BookingEmailNotification.objects.filter(
        pk=notification_id,
        state=BookingEmailNotification.State.QUEUED
    ).update(
        state=BookingEmailNotification.State.SENDING,
        updated_at=timezone.now()
    )

    if claimed != 1:
        return None

    notification = (
        BookingEmailNotification.objects
        .select_related("booking__user")
        .get(pk=notification_id)
    )

    booking = notification.booking

    notification.state = BookingEmailNotification.State.REVIEW

    try:

        if (
            booking.status != Booking.Status.CONFIRMED
            or not booking.user.is_active
            or (booking.user.email or "").strip()
            != notification.recipient_email
            or not Payment.objects.filter(
                booking=booking
            ).exists()
        ):

            notification.state = (
                BookingEmailNotification.State.SKIPPED
            )

            return notification

        result = send_booking_confirmation(booking)

        notification.message_id = str(
            result.get("messageId") or ""
        )[:255]

        notification.state = (
            BookingEmailNotification.State.ACCEPTED
        )

    except (
        requests.exceptions.RequestException,
        RuntimeError,
        ValueError,
        KeyError,
        ValidationError,
        APIValidationError
    ) as exc:

        logger.warning(
            "Booking email %s needs review: %s",
            notification.pk,
            type(exc).__name__
        )

    finally:

        notification.save(
            update_fields=[
                "state",
                "message_id",
                "updated_at"
            ]
        )

    return notification