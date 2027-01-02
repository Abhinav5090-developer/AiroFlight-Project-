import hashlib
import hmac
import re

import json

from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import RazorpayWebhookEvent

from django.conf import settings

from razorpay.resources.payment import Payment as RazorpayPayment
from razorpay.errors import BadRequestError, GatewayError, ServerError
from requests.exceptions import RequestException

from .models import RazorpayOrder

from .gateway import (
    get_client,
    GatewayUnavailable,
    PaymentReviewRequired,
    _settle_verified_payment,
)

from rest_framework.exceptions import (
    NotFound,
    PermissionDenied,
)

from razorpay.resources.refund import Refund as RazorpayRefundAPI

from .models import RazorpayRefund

from .refunds import _apply_refund_status

from .gateway import enabled


def verify_webhook_signature(raw_body, signature):

    secret = getattr(
        settings,
        "RAZORPAY_WEBHOOK_SECRET",
        ""
    )

    if not (
        enabled()
        and getattr(
            settings,
            "AIRO_ENABLE_RAZORPAY_WEBHOOKS",
            False
        ) is True
        and secret
    ):
        raise NotFound("Razorpay test webhooks are disabled.")

    if not signature or not re.fullmatch(
        r"[a-fA-F0-9]{64}",
        signature
    ):
        raise PermissionDenied("Invalid webhook signature.")

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature.lower()
    ):
        raise PermissionDenied("Webhook verification failed.")

    return hashlib.sha256(raw_body).hexdigest()
@transaction.atomic
def receive_webhook(raw_body, signature, event_id):

    if len(raw_body) > 256 * 1024:
        raise ValidationError("Webhook payload is too large.")

    body_hash = verify_webhook_signature(
        raw_body,
        signature
    )

    if not event_id or not re.fullmatch(
        r"[A-Za-z0-9_.:-]{1,128}",
        event_id
    ):
        raise ValidationError("Invalid webhook event ID.")

    try:
        data = json.loads(raw_body)

    except (ValueError, UnicodeDecodeError) as exc:
        raise ValidationError("Invalid webhook JSON.") from exc

    if not isinstance(data, dict):
        raise ValidationError("Invalid webhook data.")

    event_type = data.get("event")

    if not isinstance(event_type, str) or not re.fullmatch(
        r"[a-zA-Z0-9_.]{1,64}",
        event_type
    ):
        raise ValidationError("Invalid event type.")

    supported_events = {
        "payment.captured": "payment",
        "payment.failed": "payment",
        "refund.processed": "refund",
        "refund.failed": "refund",
    }

    resource_id = ""

    state = RazorpayWebhookEvent.State.IGNORED

    if event_type in supported_events:

        payload = data.get("payload")

        if not isinstance(payload, dict):
            raise ValidationError("Invalid event payload.")

        resource = payload.get(
            supported_events[event_type]
        )

        if not isinstance(resource, dict):
            raise ValidationError("Invalid webhook resource.")

        entity = resource.get("entity")

        if not isinstance(entity, dict):
            raise ValidationError("Missing webhook entity.")

        resource_id = entity.get("id", "")

        prefix = (
            "pay_" if supported_events[event_type] == "payment"
            else "rfnd_"
        )

        if not isinstance(resource_id, str) or not re.fullmatch(
            prefix + r"[A-Za-z0-9]{1,59}",
            resource_id
        ):
            raise ValidationError("Invalid resource ID.")

        state = RazorpayWebhookEvent.State.RECEIVED

    event, created = RazorpayWebhookEvent.objects.get_or_create(
        event_id=event_id,
        defaults={
            "event_type": event_type,
            "body_sha256": body_hash,
            "resource_id": resource_id,
            "state": state,
        }
    )

    if event.body_sha256 != body_hash:
        raise ValidationError(
            "Event ID already exists with different data."
        )

    return event, created

@transaction.atomic
def _finish_payment_event(event_pk, payment=None):

    event = RazorpayWebhookEvent.objects.select_for_update().get(
        pk=event_pk
    )

    if event.state != RazorpayWebhookEvent.State.RECEIVED:
        return event

    if event.event_type == "payment.failed":

        event.state = RazorpayWebhookEvent.State.IGNORED

    else:

        event.state = RazorpayWebhookEvent.State.REVIEW

        if (
            isinstance(payment, dict)
            and payment.get("id") == event.resource_id
            and isinstance(payment.get("order_id"), str)
            and payment.get("status") == "captured"
            and payment.get("captured") is True
            and payment.get("currency") == "INR"
            and type(payment.get("amount")) is int
            and payment["amount"] > 0
            and payment.get("amount_refunded") == 0
        ):

            order = RazorpayOrder.objects.select_related(
                "booking__user"
            ).filter(
                order_id=payment["order_id"]
            ).first()

            if order:

                try:
                    booking = _settle_verified_payment(
                        order.booking.user,
                        order.booking_id,
                        order.order_id,
                        event.resource_id,
                        payment["amount"],
                    )

                except (
                    ValidationError,
                    PaymentReviewRequired
                ):
                    booking = None

                if booking is not None:

                    event.state = (
                        RazorpayWebhookEvent.State.PROCESSED
                    )

    event.save(
        update_fields=["state", "updated_at"]
    )

    return event

def process_payment_webhook(event_pk):

    event = RazorpayWebhookEvent.objects.get(
        pk=event_pk
    )

    if event.state != RazorpayWebhookEvent.State.RECEIVED:
        return event

    if event.event_type == "payment.failed":
        return _finish_payment_event(event.pk)

    if event.event_type != "payment.captured":
        return event

    client = get_client()

    try:

        payment = RazorpayPayment(client=client).fetch(
            event.resource_id,
            timeout=10,
            allow_redirects=False,
        )

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
    ) as exc:

        raise GatewayUnavailable(
            "Webhook payment could not be verified."
        ) from exc

    return _finish_payment_event(
        event.pk,
        payment
    )
    
@transaction.atomic
def _finish_refund_event(event_pk, result):

    event = RazorpayWebhookEvent.objects.select_for_update().get(
        pk=event_pk
    )

    if event.state != RazorpayWebhookEvent.State.RECEIVED:
        return event

    event.state = RazorpayWebhookEvent.State.REVIEW

    if (
        isinstance(result, dict)
        and result.get("id") == event.resource_id
        and isinstance(result.get("payment_id"), str)
        and result.get("currency") == "INR"
        and type(result.get("amount")) is int
        and result["amount"] > 0
        and result.get("status") in [
            "pending",
            "processed",
            "failed"
        ]
    ):

        order = RazorpayOrder.objects.filter(
            payment_id=result["payment_id"],
            state=RazorpayOrder.State.PAID,
        ).first()

        refund = None

        if order:

            refund = RazorpayRefund.objects.select_related(
                "payment"
            ).filter(
                payment__booking_id=order.booking_id,
                payment__provider="razorpay-test",
            ).first()

        if (
            refund
            and refund.payment.currency == "INR"
            and int(refund.payment.amount * 100) == refund.amount_paise
            and order.amount_paise == refund.amount_paise
            and result["amount"] == refund.amount_paise
            and result.get("receipt") == refund.reference.hex
            and (
                not refund.refund_id
                or refund.refund_id == result["id"]
            )
        ):

            if (
                refund.state == RazorpayRefund.State.INITIATING
                or result["status"] == "pending"
            ):

                event.state = RazorpayWebhookEvent.State.RECEIVED

                return event

            updated = _apply_refund_status(
                order.booking_id,
                refund,
                result
            )

            if updated.state in [
                RazorpayRefund.State.PROCESSED,
                RazorpayRefund.State.FAILED,
            ]:

                event.state = RazorpayWebhookEvent.State.PROCESSED

            elif updated.state in [
                RazorpayRefund.State.INITIATING,
                RazorpayRefund.State.PENDING,
            ]:

                event.state = RazorpayWebhookEvent.State.RECEIVED

    event.save(
        update_fields=["state", "updated_at"]
    )

    return event

def process_refund_webhook(event_pk):

    event = RazorpayWebhookEvent.objects.get(
        pk=event_pk
    )

    if (
        event.state != RazorpayWebhookEvent.State.RECEIVED
        or event.event_type not in [
            "refund.processed",
            "refund.failed"
        ]
    ):
        return event

    client = get_client()

    try:

        result = RazorpayRefundAPI(client=client).fetch(
            event.resource_id,
            timeout=10,
            allow_redirects=False,
        )

    except (
        BadRequestError,
        GatewayError,
        ServerError,
        RequestException,
        ValueError,
    ) as exc:

        raise GatewayUnavailable(
            "Webhook refund could not be verified."
        ) from exc

    return _finish_refund_event(
        event.pk,
        result
    )