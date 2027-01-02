import hashlib
import hmac
import json

from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from requests.exceptions import Timeout
from rest_framework.test import APIClient

from wallet import test_wallet_services

from .models import (
    Booking,
    Payment,
    RazorpayOrder,
    RazorpayRefund,
    RazorpayWebhookEvent,
    SeatAssignment,
)


@override_settings(
    DEBUG=True,
    AIRO_ENABLE_RAZORPAY_TEST=True,
    AIRO_ENABLE_RAZORPAY_WEBHOOKS=True,
    RAZORPAY_KEY_ID="rzp_test_mock",
    RAZORPAY_KEY_SECRET="mock-api-secret",
    RAZORPAY_WEBHOOK_SECRET="mock-webhook-secret",
)
class RazorpayWebhookTests(TestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username="webhook_customer"
        )

        self.booking = (
            test_wallet_services.WalletServiceTests.make_booking(self)
        )

        self.booking.refresh_from_db()

        self.amount = int(self.booking.total_price * 100)

        self.order = RazorpayOrder.objects.create(
            booking=self.booking,
            order_id="order_test123",
            amount_paise=self.amount,
            state=RazorpayOrder.State.CREATED,
        )

        self.client = APIClient()

        self.url = "/api/travel/webhooks/razorpay/"

        self.enterContext(
            patch("bookings.gateway.razorpay.Client")
        )

        self.payment_api = self.enterContext(
            patch("bookings.webhooks.RazorpayPayment")
        ).return_value

        self.refund_api = self.enterContext(
            patch("bookings.webhooks.RazorpayRefundAPI")
        ).return_value

        self.payment_api.fetch.return_value = {
            "id": "pay_test123",
            "order_id": self.order.order_id,
            "amount": self.amount,
            "currency": "INR",
            "status": "captured",
            "captured": True,
            "amount_refunded": 0,
        }

    def send_event(
        self,
        event_type="payment.captured",
        resource_id="pay_test123",
        event_id="evt_test123",
        signature=None,
    ):

        resource = event_type.split(".")[0]

        body = json.dumps({
            "event": event_type,
            "payload": {
                resource: {
                    "entity": {
                        "id": resource_id
                    }
                }
            }
        }).encode("utf-8")

        if signature is None:

            signature = hmac.new(
                settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
                body,
                hashlib.sha256,
            ).hexdigest()

        return self.client.post(
            self.url,
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID=event_id,
        )

    def test_success_and_duplicate(self):

        first = self.send_event()

        second = self.send_event()

        self.assertEqual(first.status_code, 200)

        self.assertEqual(
            first.data["state"],
            "processed"
        )

        self.assertFalse(first.data["duplicate"])

        self.assertTrue(second.data["duplicate"])

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CONFIRMED
        )

        self.assertEqual(Payment.objects.count(), 1)

        self.assertEqual(
            RazorpayWebhookEvent.objects.count(),
            1
        )

        self.payment_api.fetch.assert_called_once()

        replay = self.send_event(
            event_id="evt_changed"
        )

        self.assertEqual(replay.status_code, 200)

        self.assertEqual(Payment.objects.count(), 1)

    def test_invalid_signature(self):

        response = self.send_event(
            signature="0" * 64
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            RazorpayWebhookEvent.objects.exists()
        )

        self.assertFalse(Payment.objects.exists())

        self.payment_api.fetch.assert_not_called()

    def test_changed_event_body_rejected(self):

        self.assertEqual(
            self.send_event().status_code,
            200
        )

        response = self.send_event(
            event_type="payment.failed"
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            RazorpayWebhookEvent.objects.count(),
            1
        )

    def test_payment_failed(self):

        response = self.send_event(
            event_type="payment.failed"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["state"],
            "ignored"
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.PENDING
        )

        self.assertFalse(Payment.objects.exists())

    def test_gateway_timeout_and_retry(self):

        self.payment_api.fetch.side_effect = Timeout()

        response = self.send_event()

        self.assertEqual(response.status_code, 502)

        self.assertEqual(
            RazorpayWebhookEvent.objects.get().state,
            "received"
        )

        self.payment_api.fetch.side_effect = None

        response = self.send_event()

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["state"],
            "processed"
        )

        self.assertEqual(Payment.objects.count(), 1)

    def make_refund(self):

        self.assertEqual(
            self.send_event().status_code,
            200
        )

        refund = RazorpayRefund.objects.create(
            payment=Payment.objects.get(
                booking=self.booking
            ),
            refund_id="rfnd_test123",
            amount_paise=self.amount,
            state=RazorpayRefund.State.PENDING,
        )

        self.refund_api.fetch.return_value = {
            "id": refund.refund_id,
            "payment_id": "pay_test123",
            "amount": self.amount,
            "currency": "INR",
            "receipt": refund.reference.hex,
            "status": "processed",
        }

        return refund

    def test_refund_webhook(self):

        refund = self.make_refund()

        for _ in range(2):

            response = self.send_event(
                event_type="refund.processed",
                resource_id=refund.refund_id,
                event_id="evt_refund123",
            )

            self.assertEqual(response.status_code, 200)

            self.assertEqual(
                response.data["state"],
                "processed"
            )

        refund.refresh_from_db()

        self.booking.refresh_from_db()

        self.assertEqual(
            refund.state,
            RazorpayRefund.State.PROCESSED
        )

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED
        )

        self.assertFalse(
            SeatAssignment.objects.filter(
                passenger__booking=self.booking,
                released_at__isnull=True,
            ).exists()
        )

        self.refund_api.fetch.assert_called_once()

    def test_refund_mismatch(self):

        refund = self.make_refund()

        self.refund_api.fetch.return_value[
            "receipt"
        ] = "wrong-receipt"

        response = self.send_event(
            event_type="refund.processed",
            resource_id=refund.refund_id,
            event_id="evt_mismatch123",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["state"],
            "review"
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CONFIRMED
        )

    @override_settings(RAZORPAY_KEY_ID="rzp_live_mock")
    def test_live_mode_blocked(self):

        response = self.send_event()

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            RazorpayWebhookEvent.objects.exists()
        )

        self.payment_api.fetch.assert_not_called()