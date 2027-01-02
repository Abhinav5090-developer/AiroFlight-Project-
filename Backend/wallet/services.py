"""AiroFlight demo credits. Install in backend/wallet/services.py.

Use the authenticated request.user for customer calls. Expose refund_booking
only through a view protected by IsSuperAdmin. All amounts are in INR.
"""

from decimal import Decimal
from uuid import UUID

from bookings import models as booking_models
from bookings.models import Booking, Payment, SeatAssignment
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from flights.models import Flight, FlightFare
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import Wallet, WalletTransaction

from bookings.notifications import queue_booking_email

PROVIDER = "demo-wallet"
MAX_BALANCE = Decimal("999999999999.99")


def require_demo():
    if not settings.DEBUG or getattr(settings, "AIRO_ENABLE_DEMO_WALLET", False) is not True:
        raise NotFound("Demo wallet is disabled.")


def _check_user(user):
    if not user.is_authenticated or not user.is_active or user.pk is None:
        raise PermissionDenied("An active customer account is required.")


def get_or_create_wallet(user):
    """Return only the supplied customer's wallet, initially at zero."""
    require_demo()
    _check_user(user)
    wallet, _ = Wallet.objects.get_or_create(user=user, defaults={"key": f"customer:{user.pk}"})
    if wallet.key == "platform":
        raise ValidationError("Invalid wallet owner.")
    return wallet


def get_balance(user):
    return get_or_create_wallet(user).balance


def transaction_history(user):
    require_demo()
    _check_user(user)
    return WalletTransaction.objects.filter(wallet__user=user).order_by("-created_at", "-pk")


def _lock_customer(user):
    wallet = get_or_create_wallet(user)
    return Wallet.objects.select_for_update().get(pk=wallet.pk, user=user)


def _lock_platform():
    wallet, _ = Wallet.objects.get_or_create(key="platform", defaults={"user": None})
    if wallet.user_id is not None:
        raise ValidationError("Invalid platform wallet owner.")
    return Wallet.objects.select_for_update().get(pk=wallet.pk, user__isnull=True)


def _post(wallet, kind, amount, reference, booking=None):
    """Apply one signed change inside the caller's atomic transaction."""
    changed = Wallet.objects.filter(
        pk=wallet.pk,
        balance__gte=max(0, -amount),
        balance__lte=MAX_BALANCE - max(0, amount),
    ).update(balance=F("balance") + amount, updated_at=timezone.now())
    if changed != 1:
        raise ValidationError("Insufficient balance." if amount < 0 else "Wallet limit exceeded.")
    wallet.refresh_from_db(fields=["balance"])
    return WalletTransaction.objects.create(
        wallet=wallet,
        booking=booking,
        kind=kind,
        reference=reference,
        amount=amount,
        balance_after=wallet.balance,
    )


@transaction.atomic
def recharge(user, amount, request_id):
    """One demo credit per customer and UUID, even if a request is retried."""
    require_demo()
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("1.00"),
        max_value=Decimal("50000.00"),
    ).run_validation(amount)
    try:
        reference = str(UUID(str(request_id)))
    except ValueError as exc:
        raise ValidationError({"request_id": "Use a valid UUID."}) from exc
    wallet = _lock_customer(user)
    previous = WalletTransaction.objects.filter(
        wallet=wallet, kind="recharge", reference=reference
    ).first()
    if previous:
        if previous.amount != amount:
            raise ValidationError({"request_id": "Already used for a different amount."})
        return previous
    return _post(wallet, "recharge", amount, reference)


def _lock_inventory(booking):
    # Match the booking service's lock order before locking either wallet.
    flight = Flight.objects.select_for_update().get(pk=booking.fare.flight_id)
    fare = FlightFare.objects.select_for_update().get(pk=booking.fare_id, flight=flight)
    seats = SeatAssignment.objects.select_for_update().filter(
        passenger__booking=booking, flight=flight, released_at__isnull=True
    )
    if (
        len(list(seats.values_list("pk", flat=True))) != booking.quantity
        or fare.reserved < booking.quantity
    ):
        raise ValidationError("The reservation no longer has all its seats.")
    return flight, fare, seats


def _validate_hold(booking):
    # The checkout version with a seat map also checks the full flight snapshot.
    from bookings import services

    if hasattr(services, "validate_hold"):
        services.validate_hold(booking)
    if booking.status != Booking.Status.PENDING or booking.expires_at <= timezone.now():
        raise ValidationError("This reservation is no longer awaiting payment.")
    flight, fare, _ = _lock_inventory(booking)
    if (
        flight.status != "scheduled"
        or flight.departure_time <= timezone.now()
        or not fare.is_active
        or fare.reserved > fare.capacity
        or any(
            not obj.is_active or obj.is_deleted
            for obj in (
                flight,
                flight.aircraft,
                flight.aircraft.airline,
                flight.departure_airport,
                flight.arrival_airport,
            )
        )
    ):
        raise ValidationError("The flight or fare is unavailable.")
    if (
        booking.quantity < 1
        or booking.total_price < 0
        or booking.total_price != booking.quantity * booking.unit_price
    ):
        raise ValidationError("Invalid booking total.")


def _confirm(booking):
    from bookings import services

    if hasattr(services, "confirm_locked"):
        return services.confirm_locked(booking, PROVIDER)
    # Earlier versions of the bookings app only have release_pending().
    now = timezone.now()
    changed = Booking.objects.filter(
        pk=booking.pk, status=Booking.Status.PENDING, expires_at__gt=now
    ).update(status=Booking.Status.CONFIRMED, updated_at=now)
    if changed != 1:
        raise ValidationError("This reservation expired or changed. Please check its status.")
    Payment.objects.create(booking=booking, amount=booking.total_price, provider=PROVIDER)
    booking.refresh_from_db()
    return booking


@transaction.atomic
@transaction.atomic
def pay_booking(user, booking_id):
    """Settle the booking and queue its confirmation email."""

    require_demo()
    _check_user(user)

    booking = Booking.objects.select_for_update().filter(
        pk=booking_id,
        user=user
    ).first()

    if booking is None:
        raise NotFound("Booking not found.")

    payment = Payment.objects.filter(
        booking=booking
    ).first()

    if payment:

        if (
            booking.status == Booking.Status.CONFIRMED
            and payment.provider == PROVIDER
        ):
            return booking

        raise ValidationError(
            "The booking already has a payment."
        )

    order_model = getattr(
        booking_models,
        "RazorpayOrder",
        None
    )

    if (
        order_model is not None
        and order_model.objects.filter(
            booking=booking
        ).exists()
    ):
        raise ValidationError(
            "A Razorpay order already exists for this booking."
        )

    _validate_hold(booking)

    customer = _lock_customer(user)
    platform = _lock_platform()

    amount = booking.total_price

    _post(
        customer,
        "booking_debit",
        -amount,
        booking.reference,
        booking
    )

    _post(
        platform,
        "booking_credit",
        amount,
        booking.reference,
        booking
    )

    booking = _confirm(booking)

    queue_booking_email(booking)

    return booking


@transaction.atomic
def refund_booking(booking_id):
    """Admin view only. Reverse a wallet payment and release its seats once."""
    require_demo()
    booking = Booking.objects.select_for_update().filter(pk=booking_id).first()
    if booking is None:
        raise NotFound("Booking not found.")
    entries = WalletTransaction.objects.filter(booking=booking, reference=booking.reference)
    if (
        booking.status == Booking.Status.CANCELLED
        and entries.filter(kind="refund_credit", wallet__user_id=booking.user_id).exists()
    ):
        return booking
    payment = Payment.objects.filter(booking=booking, provider=PROVIDER).first()
    if booking.status != Booking.Status.CONFIRMED or payment is None:
        raise ValidationError("Only confirmed demo wallet payments can be refunded.")
    flight, fare, seats = _lock_inventory(booking)
    customer = _lock_customer(booking.user)
    platform = _lock_platform()
    amount = payment.amount
    if (
        amount < 0
        or amount != booking.total_price
        or not entries.filter(wallet=customer, kind="booking_debit", amount=-amount).exists()
        or not entries.filter(wallet=platform, kind="booking_credit", amount=amount).exists()
    ):
        raise ValidationError("The original wallet entries do not match this payment.")
    now = timezone.now()
    if flight.departure_time <= now:
        raise ValidationError("Cannot refund after departure.")
    changed = Booking.objects.filter(pk=booking.pk, status=Booking.Status.CONFIRMED).update(
        status=Booking.Status.CANCELLED, updated_at=now
    )
    if changed != 1:
        raise ValidationError("The booking status changed. Please try again.")
    _post(platform, "refund_debit", -amount, booking.reference, booking)
    _post(customer, "refund_credit", amount, booking.reference, booking)
    released = FlightFare.objects.filter(pk=fare.pk, reserved__gte=booking.quantity).update(
        reserved=F("reserved") - booking.quantity
    )
    if released != 1 or seats.update(released_at=now) != booking.quantity:
        raise ValidationError("Could not release all seats. Refund rolled back.")
    booking.refresh_from_db()
    return booking
