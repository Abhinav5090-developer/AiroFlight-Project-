import re
import razorpay
import hashlib
import hmac


from urllib.parse import urlsplit
from django.conf import settings
from razorpay.resources.payment_link import PaymentLink
from django.db import transaction
from django.utils import timezone
from razorpay.resources.order import Order
from razorpay.resources.payment import Payment as RazorpayPayment
from razorpay.errors import (
    BadRequestError,
    GatewayError,
    ServerError,
)

from requests.exceptions import RequestException
from .notifications import queue_booking_email
from rest_framework.exceptions import (
    APIException,
    NotFound,
    ValidationError,
)

from .models import Booking, Payment, RazorpayOrder


class GatewayUnavailable(APIException):

    status_code = 502

    default_detail = (
        "Razorpay order needs review. " "Do not pay this booking again yet."
    )


# Allow only Razorpay test mode
def enabled():

    return (
        settings.DEBUG
        and getattr(settings, "AIRO_ENABLE_RAZORPAY_TEST", False) is True
        and getattr(settings, "RAZORPAY_KEY_ID", "").startswith("rzp_test_")
        and bool(getattr(settings, "RAZORPAY_KEY_SECRET", ""))
    )


# Initialize Razorpay client
def get_client():

    if not enabled():

        raise NotFound("Razorpay test payment is disabled.")

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    client.enable_retry(False)

    return client


# Reserve one Razorpay order per booking
@transaction.atomic(durable=True)
def _reserve_order(user, booking_id, checkout_mode=RazorpayOrder.CheckoutMode.STANDARD):

    from wallet.services import _validate_hold

    booking = (
        Booking.objects.select_for_update().filter(pk=booking_id, user=user).first()
    )

    if booking is None:
        raise NotFound("Booking not found.")

    if Payment.objects.filter(booking=booking).exists():
        raise ValidationError("This booking already has a payment.")

    _validate_hold(booking)

    amount = int(booking.total_price * 100)

    if amount < 100:
        raise ValidationError("Razorpay requires at least INR 1.00.")

    order, created = RazorpayOrder.objects.get_or_create(
        booking=booking,
        defaults={
            "amount_paise": amount,
            "checkout_mode": checkout_mode,
        },
    )

    if order.checkout_mode != checkout_mode:
        raise ValidationError(
            "Another payment method has already " "been initiated for this booking."
        )

    if not created:

        if order.state != RazorpayOrder.State.CREATED or order.amount_paise != amount:
            raise ValidationError("Payment is in progress or needs review.")

        if checkout_mode == RazorpayOrder.CheckoutMode.STANDARD and not order.order_id:
            raise ValidationError("Razorpay order is incomplete.")

        if checkout_mode == RazorpayOrder.CheckoutMode.PAYMENT_LINK and not (
            order.payment_link_id and order.payment_link_url
        ):
            raise ValidationError("Payment link is incomplete.")

    return order, created, booking.reference


# Create payment order
def create_razorpay_order(user, booking_id):

    client = get_client()

    order, created, receipt = _reserve_order(user, booking_id)

    if created:

        payload = {
            "amount": order.amount_paise,
            "currency": "INR",
            "receipt": receipt,
            "partial_payment": False,
        }

        try:

            order_api = Order(client=client)

            result = order_api.create(payload, timeout=10, allow_redirects=False)

            if (
                not isinstance(result, dict)
                or not re.fullmatch(r"order_[A-Za-z0-9]{1,58}", str(result.get("id")))
                or result.get("amount") != order.amount_paise
                or result.get("currency") != "INR"
                or result.get("receipt") != receipt
                or result.get("status") != "created"
            ):

                raise ValueError("Unexpected order response.")

        except (
            BadRequestError,
            GatewayError,
            ServerError,
            RequestException,
            ValueError,
        ) as exc:

            RazorpayOrder.objects.filter(pk=order.pk).update(
                state=RazorpayOrder.State.REVIEW, updated_at=timezone.now()
            )

            raise GatewayUnavailable() from exc

        order.order_id = result["id"]
        order.state = RazorpayOrder.State.CREATED

        order.save(update_fields=["order_id", "state", "updated_at"])

        order, _, _ = _reserve_order(user, booking_id)

    return {
        "booking_id": order.booking_id,
        "order_id": order.order_id,
        "amount": order.amount_paise,
        "currency": "INR",
        "key_id": settings.RAZORPAY_KEY_ID,
        "test_mode": True,
    }


def create_razorpay_payment_link(user, booking_id):

    client = get_client()

    order, created, reference = _reserve_order(
        user, booking_id, RazorpayOrder.CheckoutMode.PAYMENT_LINK
    )

    if created:

        expires_at = int(order.booking.expires_at.timestamp())

        payload = {
            "amount": order.amount_paise,
            "currency": "INR",
            "accept_partial": False,
            "reference_id": reference,
            "description": "AiroFlight ticket booking",
            "expire_by": expires_at,
            "notify": {
                "sms": False,
                "email": False,
            },
            "reminder_enable": False,
        }

        try:

            payment_link_api = PaymentLink(client=client)

            result = payment_link_api.create(
                    payload,
                    timeout=10,
                    allow_redirects=False
                )

            if not isinstance(result, dict):
                raise ValueError("Invalid payment link response.")

            url = urlsplit(str(result.get("short_url", "")))

            host = url.hostname or ""

            if (
                not re.fullmatch(r"plink_[A-Za-z0-9]+", str(result.get("id")))
                or result.get("amount") != order.amount_paise
                or result.get("currency") != "INR"
                or result.get("reference_id") != reference
                or result.get("expire_by") != expires_at
                or result.get("accept_partial") is not False
                or result.get("status") != "created"
                or url.scheme != "https"
                or not (
                    host == "rzp.io"
                    or host == "razorpay.com"
                    or host.endswith(".razorpay.com")
                )
            ):
                raise ValueError("Unexpected payment link response.")

        except (
            BadRequestError,
            GatewayError,
            ServerError,
            RequestException,
            ValueError,
        ) as exc:

            RazorpayOrder.objects.filter(pk=order.pk).update(
                state=RazorpayOrder.State.REVIEW, updated_at=timezone.now()
            )

            raise GatewayUnavailable("Payment link needs review.") from exc

        order.payment_link_id = result["id"]
        order.payment_link_url = result["short_url"]
        order.state = RazorpayOrder.State.CREATED

        order.save(
            update_fields=[
                "payment_link_id",
                "payment_link_url",
                "state",
                "updated_at",
            ]
        )

        order, _, _ = _reserve_order(
            user, booking_id, RazorpayOrder.CheckoutMode.PAYMENT_LINK
        )

    return {
        "booking_id": order.booking_id,
        "payment_link_id": order.payment_link_id,
        "payment_url": order.payment_link_url,
        "amount": order.amount_paise,
        "currency": "INR",
        "expires_at": order.booking.expires_at,
        "test_mode": True,
    }


class PaymentReviewRequired(APIException):

    status_code = 409

    default_detail = "Payment needs review. Do not pay again."


# Confirm a verified payment
@transaction.atomic
def _settle_verified_payment(user, booking_id, order_id, payment_id, amount_paise):

    from wallet.services import _validate_hold

    booking = Booking.objects.select_for_update().get(pk=booking_id, user=user)

    order = RazorpayOrder.objects.select_for_update().get(
        booking=booking, order_id=order_id
    )

    existing = Payment.objects.filter(booking=booking).first()

    # Prevent duplicate payment confirmation
    if order.state == RazorpayOrder.State.PAID:

        if (
            order.payment_id == payment_id
            and existing
            and existing.provider == "razorpay-test"
            and booking.status == Booking.Status.CONFIRMED
        ):
            return booking

        raise ValidationError("Payment is already recorded or booking is closed.")

    if order.payment_id and order.payment_id != payment_id:

        raise PaymentReviewRequired()

    def mark_for_review():

        order.payment_id = payment_id
        order.state = RazorpayOrder.State.REVIEW

        order.save(update_fields=["payment_id", "state", "updated_at"])

        return None

    if (
        existing
        or order.amount_paise != amount_paise
        or int(booking.total_price * 100) != amount_paise
    ):

        return mark_for_review()

    try:

        _validate_hold(booking)

    except APIException:

        return mark_for_review()

    now = timezone.now()

    changed = Booking.objects.filter(
        pk=booking.pk, status=Booking.Status.PENDING, expires_at__gt=now
    ).update(status=Booking.Status.CONFIRMED, updated_at=now)

    if changed != 1:

        return mark_for_review()

    Payment.objects.create(
        booking=booking,
        amount=booking.total_price,
        currency="INR",
        provider="razorpay-test",
    )

    order.payment_id = payment_id

    order.state = RazorpayOrder.State.PAID

    order.save(update_fields=["payment_id", "state", "updated_at"])

    booking.refresh_from_db()

    queue_booking_email(booking)

    return booking


# Verify Razorpay payment
def verify_razorpay_payment(
    user, booking_id, razorpay_order_id, razorpay_payment_id, razorpay_signature
):

    client = get_client()

    order = RazorpayOrder.objects.filter(
        booking_id=booking_id, booking__user=user
    ).first()

    if order is None or not order.order_id:

        raise NotFound("Razorpay order not found.")

    if order.order_id != razorpay_order_id:

        raise ValidationError("Razorpay order ID does not match.")

    if not re.fullmatch(r"pay_[A-Za-z0-9]{1,60}", razorpay_payment_id):

        raise ValidationError("Invalid Razorpay payment ID.")

    if not re.fullmatch(r"[a-fA-F0-9]{64}", razorpay_signature):

        raise ValidationError("Invalid payment signature.")

    message = (f"{order.order_id}|{razorpay_payment_id}").encode()

    expected_signature = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(), message, hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_signature, razorpay_signature.lower()):

        raise ValidationError("Invalid payment signature.")

    # Fetch payment directly from Razorpay
    try:

        payment = RazorpayPayment(client=client).fetch(
            razorpay_payment_id, timeout=10, allow_redirects=False
        )

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
    ) as exc:

        raise GatewayUnavailable("Payment status could not be verified.") from exc

    if (
        not isinstance(payment, dict)
        or payment.get("id") != razorpay_payment_id
        or payment.get("order_id") != order.order_id
        or payment.get("amount") != order.amount_paise
        or payment.get("currency") != "INR"
    ):

        raise ValidationError("Payment details do not match the booking.")

    if (
        payment.get("status") != "captured"
        or payment.get("captured") is not True
        or payment.get("amount_refunded") != 0
    ):

        raise PaymentReviewRequired("Payment is not fully captured or was refunded.")

    booking = _settle_verified_payment(
        user, booking_id, order.order_id, razorpay_payment_id, payment["amount"]
    )

    if booking is None:

        raise PaymentReviewRequired()

    return booking

@transaction.atomic
def _settle_verified_payment_link(
    user,
    booking_id,
    link_id,
    order_id,
    payment_id,
    amount_paise
):

    booking = Booking.objects.select_for_update().filter(
        pk=booking_id,
        user=user
    ).first()

    if booking is None:
        raise NotFound("Booking not found.")

    order = RazorpayOrder.objects.select_for_update().filter(
        booking=booking,
        checkout_mode=RazorpayOrder.CheckoutMode.PAYMENT_LINK,
        payment_link_id=link_id
    ).first()

    if order is None:
        raise NotFound("Payment link not found.")

    if order.state not in [
        RazorpayOrder.State.CREATED,
        RazorpayOrder.State.PAID,
    ]:
        raise PaymentReviewRequired()

    if order.order_id and order.order_id != order_id:
        raise PaymentReviewRequired()

    if not order.order_id:

        order.order_id = order_id

        order.save(
            update_fields=["order_id", "updated_at"]
        )

    return _settle_verified_payment(
        user,
        booking_id,
        order_id,
        payment_id,
        amount_paise
    )
    
def verify_razorpay_payment_link(user, booking_id):

    client = get_client()

    order = RazorpayOrder.objects.filter(
        booking_id=booking_id,
        booking__user=user,
        checkout_mode=RazorpayOrder.CheckoutMode.PAYMENT_LINK
    ).select_related("booking").first()

    if order is None or not order.payment_link_id:
        raise NotFound("Payment link not found.")

    if order.state == RazorpayOrder.State.REVIEW:
        raise PaymentReviewRequired()

    try:

        link = PaymentLink(client=client).fetch(
            order.payment_link_id,
            timeout=10,
            allow_redirects=False
        )

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
    ) as exc:

        raise GatewayUnavailable(
            "Unable to verify payment link."
        ) from exc

    if (
        not isinstance(link, dict)
        or link.get("id") != order.payment_link_id
        or link.get("reference_id") != order.booking.reference
        or link.get("amount") != order.amount_paise
        or link.get("currency") != "INR"
    ):
        raise PaymentReviewRequired()

    if link.get("status") != "paid":

        return {
            "booking_id": booking_id,
            "booking_status": order.booking.status,
            "payment_status": link.get("status"),
            "test_mode": True,
        }

    if link.get("amount_paid") != order.amount_paise:
        raise PaymentReviewRequired()

    payments = [
        p for p in (link.get("payments") or [])
        if isinstance(p, dict)
        and p.get("status") == "captured"
    ]

    if (
        len(payments) != 1
        or payments[0].get("amount") != order.amount_paise
    ):
        raise PaymentReviewRequired()

    payment_id = payments[0].get("payment_id")
    order_id = link.get("order_id")

    if (
        not re.fullmatch(
            r"pay_[A-Za-z0-9]{1,60}",
            str(payment_id)
        )
        or not re.fullmatch(
            r"order_[A-Za-z0-9]{1,58}",
            str(order_id)
        )
    ):
        raise PaymentReviewRequired()

    try:

        payment = RazorpayPayment(client=client).fetch(
            payment_id,
            timeout=10,
            allow_redirects=False
        )

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
    ) as exc:

        raise GatewayUnavailable(
            "Unable to verify payment."
        ) from exc

    if (
        not isinstance(payment, dict)
        or payment.get("id") != payment_id
        or payment.get("order_id") != order_id
        or payment.get("amount") != order.amount_paise
        or payment.get("currency") != "INR"
        or payment.get("status") != "captured"
        or payment.get("captured") is not True
        or payment.get("amount_refunded") != 0
    ):
        raise PaymentReviewRequired()

    booking = _settle_verified_payment_link(
        user,
        booking_id,
        order.payment_link_id,
        order_id,
        payment_id,
        payment["amount"]
    )

    if booking is None:
        raise PaymentReviewRequired()

    return {
        "booking_id": booking.pk,
        "booking_status": booking.status,
        "payment_status": "paid",
        "amount_paid": str(booking.total_price),
        "currency": "INR",
        "test_mode": True,
    }