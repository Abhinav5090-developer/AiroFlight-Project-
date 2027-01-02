import re

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from razorpay.resources.payment import Payment as RazorpayPayment
from razorpay.errors import BadRequestError, GatewayError, ServerError
from requests.exceptions import RequestException

from rest_framework.exceptions import (
    NotFound,
    ValidationError,
    PermissionDenied,
)

from flights.models import FlightFare
from wallet.services import _lock_inventory

from .models import Booking, Payment, RazorpayOrder, RazorpayRefund
from .gateway import get_client, GatewayUnavailable


@transaction.atomic(durable=True)
def reserve_refund(booking_id, *, retry_review=False):

    booking = Booking.objects.select_for_update().filter(
        pk=booking_id
    ).first()

    if booking is None:
        raise NotFound("Booking not found.")

    payment = Payment.objects.filter(
        booking=booking,
        provider="razorpay-test"
    ).first()

    if payment is None:
        raise ValidationError("No Razorpay payment found.")

    order = RazorpayOrder.objects.filter(
        booking=booking,
        state=RazorpayOrder.State.PAID
    ).first()

    if order is None or not order.payment_id or not order.order_id:
        raise ValidationError("Razorpay payment is not verified.")

    existing = RazorpayRefund.objects.filter(
        payment=payment
    ).first()

    if existing and not (
        retry_review
        and existing.state == RazorpayRefund.State.REVIEW
        and not existing.refund_id
    ):
        return existing, order, False

    if retry_review and existing is None:
        raise ValidationError("No existing refund to retry.")

    if booking.status != Booking.Status.CONFIRMED:
        raise ValidationError(
            "Only confirmed bookings can be refunded."
        )

    flight, _, _ = _lock_inventory(booking)

    if flight.departure_time <= timezone.now():
        raise ValidationError("Cannot refund after departure.")

    amount = int(payment.amount * 100)

    if (
        payment.currency != "INR"
        or payment.amount != booking.total_price
        or amount != order.amount_paise
        or amount <= 0
    ):
        raise ValidationError("Payment amount needs review.")

    if existing:

        if existing.amount_paise != amount:
            raise ValidationError("Refund amount does not match.")

        existing.state = RazorpayRefund.State.INITIATING

        existing.save(
            update_fields=["state", "updated_at"]
        )

        return existing, order, True

    refund = RazorpayRefund.objects.create(
        payment=payment,
        amount_paise=amount,
    )

    return refund, order, True


@transaction.atomic
def complete_refund(booking_id, refund_pk):

    booking = Booking.objects.select_for_update().get(
        pk=booking_id
    )

    refund = RazorpayRefund.objects.select_for_update().get(
        pk=refund_pk,
        payment__booking=booking
    )

    if refund.state == RazorpayRefund.State.PROCESSED:
        return refund

    if (
        not refund.refund_id
        or refund.state != RazorpayRefund.State.PENDING
    ):
        raise ValidationError("Refund needs verification.")

    if booking.status != Booking.Status.CONFIRMED:
        raise ValidationError("Booking status needs review.")

    _, fare, seats = _lock_inventory(booking)

    released = FlightFare.objects.filter(
        pk=fare.pk,
        reserved__gte=booking.quantity
    ).update(
        reserved=F("reserved") - booking.quantity
    )

    if released != 1:
        raise ValidationError("Could not release reservation.")

    if seats.update(
        released_at=timezone.now()
    ) != booking.quantity:
        raise ValidationError("Could not release seats.")

    booking.status = Booking.Status.CANCELLED

    booking.save(
        update_fields=["status", "updated_at"]
    )

    refund.state = RazorpayRefund.State.PROCESSED

    refund.save(
        update_fields=["state", "updated_at"]
    )

    return refund


def create_razorpay_refund(
    admin,
    booking_id,
    *,
    retry_review=False
):

    if not (
        admin.is_authenticated
        and admin.is_active
        and admin.is_staff
        and admin.is_superuser
    ):
        raise PermissionDenied("Admin access required.")

    client = get_client()

    refund, order, created = reserve_refund(
        booking_id,
        retry_review=retry_review
    )

    if not created:
        return refund

    try:

        gateway_payment = RazorpayPayment(client=client)

        original = gateway_payment.fetch(
            order.payment_id,
            timeout=10,
            allow_redirects=False
        )

        if (
            not isinstance(original, dict)
            or original.get("id") != order.payment_id
            or original.get("order_id") != order.order_id
            or original.get("status") != "captured"
            or original.get("amount") != refund.amount_paise
            or original.get("currency") != "INR"
            or original.get("amount_refunded") != 0
        ):
            raise ValueError("Original payment needs review.")

        previous_refunds = gateway_payment.fetch_multiple_refund(
            order.payment_id,
            timeout=10,
            allow_redirects=False
        )

        if (
            not isinstance(previous_refunds, dict)
            or previous_refunds.get("count") != 0
            or previous_refunds.get("items") != []
        ):
            raise ValueError(
                "Razorpay already has a refund record or needs review."
            )

        result = gateway_payment.refund(
            order.payment_id,
            {
                "amount": refund.amount_paise,
                "speed": "normal",
                "receipt": refund.reference.hex,
            },
            timeout=10,
            allow_redirects=False
        )

        if (
            not isinstance(result, dict)
            or not re.fullmatch(
                r"rfnd_[A-Za-z0-9]{1,59}",
                str(result.get("id"))
            )
            or result.get("payment_id") != order.payment_id
            or result.get("amount") != refund.amount_paise
            or result.get("currency") != "INR"
            or result.get("receipt") != refund.reference.hex
            or result.get("status") not in [
                "pending",
                "processed",
                "failed",
            ]
        ):
            raise ValueError("Unexpected refund response.")

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
        TypeError,
    ) as exc:

        refund.state = RazorpayRefund.State.REVIEW

        refund.save(
            update_fields=["state", "updated_at"]
        )

        raise GatewayUnavailable(
            "Refund needs review. Do not request another refund."
        ) from exc

    refund.refund_id = result["id"]

    if result["status"] == "failed":
        refund.state = RazorpayRefund.State.FAILED
    else:
        refund.state = RazorpayRefund.State.PENDING

    refund.save(
        update_fields=[
            "refund_id",
            "state",
            "updated_at",
        ]
    )

    if result["status"] == "processed":

        try:
            return complete_refund(booking_id, refund.pk)

        except ValidationError:

            refund.state = RazorpayRefund.State.REVIEW

            refund.save(
                update_fields=["state", "updated_at"]
            )

            raise

    return refund
@transaction.atomic
def _apply_refund_status(booking_id, observed, result):

    booking = Booking.objects.select_for_update().get(
        pk=booking_id
    )

    refund = RazorpayRefund.objects.select_for_update().get(
        pk=observed.pk,
        payment__booking=booking
    )

    if (
        refund.state in [
            RazorpayRefund.State.PROCESSED,
            RazorpayRefund.State.INITIATING,
        ]
        or refund.updated_at != observed.updated_at
    ):
        return refund

    refund.refund_id = result["id"]

    refund.state = (
        RazorpayRefund.State.FAILED
        if result["status"] == "failed"
        else RazorpayRefund.State.PENDING
    )

    refund.save(
        update_fields=["refund_id", "state", "updated_at"]
    )

    if result["status"] == "processed":

        try:
            return complete_refund(booking_id, refund.pk)

        except ValidationError:

            refund.state = RazorpayRefund.State.REVIEW

            refund.save(
                update_fields=["state", "updated_at"]
            )


    return refund
def reconcile_razorpay_refund(admin, booking_id):

    if not (
        admin.is_authenticated
        and admin.is_active
        and admin.is_staff
        and admin.is_superuser
    ):
        raise PermissionDenied("Admin access required.")

    client = get_client()

    refund = RazorpayRefund.objects.select_related(
        "payment"
    ).filter(
        payment__booking_id=booking_id,
        payment__provider="razorpay-test",
    ).first()

    if refund is None:
        raise NotFound("Refund record not found.")

    if refund.state == RazorpayRefund.State.PROCESSED:
        return refund

    if refund.state == RazorpayRefund.State.INITIATING:
        raise ValidationError(
            "Refund request is still being initiated."
        )

    order = RazorpayOrder.objects.filter(
        booking_id=booking_id,
        state=RazorpayOrder.State.PAID,
    ).first()

    if (
        order is None
        or not order.payment_id
        or refund.payment.currency != "INR"
        or int(refund.payment.amount * 100) != refund.amount_paise
        or order.amount_paise != refund.amount_paise
    ):
        raise ValidationError("Original payment needs review.")

    gateway = RazorpayPayment(client=client)

    try:

        if refund.refund_id:

            result = gateway.fetch_refund_id(
                order.payment_id,
                refund.refund_id,
                timeout=10,
                allow_redirects=False,
            )

        else:

            collection = gateway.fetch_multiple_refund(
                order.payment_id,
                timeout=10,
                allow_redirects=False,
            )

            if not isinstance(collection, dict):
                raise ValueError("Invalid refund collection.")

            items = collection.get("items")

            if collection.get("count") == 0 and items == []:
                return refund

            if (
                not isinstance(items, list)
                or len(items) != 1
                or collection.get("count") != 1
            ):
                raise ValueError("Refund collection needs review.")

            result = items[0]

        if (
            not isinstance(result, dict)
            or not re.fullmatch(
                r"rfnd_[A-Za-z0-9]{1,59}",
                str(result.get("id"))
            )
            or (
                refund.refund_id
                and result.get("id") != refund.refund_id
            )
            or result.get("payment_id") != order.payment_id
            or result.get("amount") != refund.amount_paise
            or result.get("currency") != "INR"
            or result.get("receipt") != refund.reference.hex
            or result.get("status") not in [
                "pending",
                "processed",
                "failed"
            ]
        ):
            raise ValueError("Refund details do not match.")

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
        TypeError,
    ) as exc:

        raise GatewayUnavailable(
            "Refund status could not be safely verified."
        ) from exc

    return _apply_refund_status(
        booking_id,
        refund,
        result
    )