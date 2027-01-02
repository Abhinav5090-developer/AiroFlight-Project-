from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings

from razorpay.errors import BadRequestError

from rest_framework.exceptions import NotFound, PermissionDenied

from flights.models import FlightFare
from wallet import test_wallet_services
from wallet.models import WalletTransaction

from .gateway import GatewayUnavailable
from .models import (
    Booking,
    Payment,
    RazorpayOrder,
    RazorpayRefund,
    SeatAssignment,
)
from .refunds import create_razorpay_refund


@override_settings(
    DEBUG=True,
    AIRO_ENABLE_RAZORPAY_TEST=True,
    RAZORPAY_KEY_ID="rzp_test_mock",
    RAZORPAY_KEY_SECRET="mock-secret",
)
class RazorpayRefundTests(TransactionTestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="refund_customer"
        )

        self.admin = User.objects.create_superuser(
            username="refund_admin",
            email="admin@example.test",
            password="test-only-password",
        )

        self.booking = (
            test_wallet_services.WalletServiceTests.make_booking(self)
        )

        self.booking.status = Booking.Status.CONFIRMED
        self.booking.save(update_fields=["status"])
        self.booking.refresh_from_db()

        self.amount = int(self.booking.total_price * 100)

        self.reserved = self.booking.fare.reserved

        Payment.objects.create(
            booking=self.booking,
            amount=self.booking.total_price,
            currency="INR",
            provider="razorpay-test",
        )

        self.order = RazorpayOrder.objects.create(
            booking=self.booking,
            order_id="order_mock123",
            payment_id="pay_mock123",
            amount_paise=self.amount,
            state=RazorpayOrder.State.PAID,
        )

        sdk = patch("bookings.gateway.razorpay.Client")

        self.sdk = sdk.start()

        self.addCleanup(sdk.stop)

        resource = patch("bookings.refunds.RazorpayPayment")

        self.gateway = resource.start().return_value

        self.addCleanup(resource.stop)

        self.gateway.fetch.return_value = {
            "id": self.order.payment_id,
            "order_id": self.order.order_id,
            "status": "captured",
            "amount": self.amount,
            "currency": "INR",
            "captured": True,
            "amount_refunded": 0,
        }

        self.gateway.fetch_multiple_refund.return_value = {
            "count": 0,
            "entity": "collection",
            "items": [],
        }

        self.gateway.refund.side_effect = self.mock_refund

        self.remote_status = "processed"

    def mock_refund(self, payment_id, data, **kwargs):

        self.assertEqual(payment_id, self.order.payment_id)

        self.assertEqual(data["amount"], self.amount)

        return {
            "id": "rfnd_mock123",
            "payment_id": payment_id,
            "amount": data["amount"],
            "currency": "INR",
            "receipt": data["receipt"],
            "status": self.remote_status,
        }

    def refund(self, **kwargs):

        return create_razorpay_refund(
            self.admin,
            self.booking.pk,
            **kwargs
        )

    def assert_reservation_retained(self):

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CONFIRMED
        )

        self.assertEqual(
            FlightFare.objects.get(
                pk=self.booking.fare_id
            ).reserved,
            self.reserved,
        )

        self.assertEqual(
            SeatAssignment.objects.filter(
                passenger__booking=self.booking,
                released_at__isnull=True,
            ).count(),
            self.booking.quantity,
        )

    def test_success_and_duplicate_refund(self):

        first = self.refund()

        second = self.refund()

        self.assertEqual(
            first.state,
            RazorpayRefund.State.PROCESSED
        )

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            RazorpayRefund.objects.count(),
            1
        )

        self.gateway.refund.assert_called_once()

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CANCELLED
        )

        self.assertEqual(
            FlightFare.objects.get(
                pk=self.booking.fare_id
            ).reserved,
            self.reserved - self.booking.quantity,
        )

        self.assertFalse(
            SeatAssignment.objects.filter(
                passenger__booking=self.booking,
                released_at__isnull=True,
            ).exists()
        )

        self.assertFalse(
            WalletTransaction.objects.filter(
                booking=self.booking
            ).exists()
        )

    def test_pending_refund(self):

        self.remote_status = "pending"

        self.assertEqual(
            self.refund().state,
            RazorpayRefund.State.PENDING
        )

        self.assert_reservation_retained()

    def test_failed_refund(self):

        self.remote_status = "failed"

        self.assertEqual(
            self.refund().state,
            RazorpayRefund.State.FAILED
        )

        self.assert_reservation_retained()

    def test_gateway_error_needs_review(self):

        self.gateway.refund.side_effect = BadRequestError(
            "invalid request sent"
        )

        with self.assertRaises(GatewayUnavailable):
            self.refund()

        self.assertEqual(
            self.refund().state,
            RazorpayRefund.State.REVIEW
        )

        self.gateway.refund.assert_called_once()

        self.assert_reservation_retained()

    def test_existing_gateway_refund_blocks_request(self):

        self.gateway.fetch_multiple_refund.return_value = {
            "count": 1,
            "items": [{"id": "rfnd_previous"}],
        }

        with self.assertRaises(GatewayUnavailable):
            self.refund()

        self.gateway.refund.assert_not_called()

        self.assert_reservation_retained()

    def test_review_retry_reuses_record(self):

        self.gateway.refund.side_effect = BadRequestError(
            "invalid request sent"
        )

        with self.assertRaises(GatewayUnavailable):
            self.refund()

        existing = RazorpayRefund.objects.get(
            payment__booking=self.booking
        )

        self.gateway.refund.side_effect = self.mock_refund

        result = self.refund(retry_review=True)

        self.assertEqual(result.pk, existing.pk)

        self.assertEqual(
            result.reference,
            existing.reference
        )

        self.assertEqual(
            result.state,
            RazorpayRefund.State.PROCESSED
        )

        self.assertEqual(
            RazorpayRefund.objects.count(),
            1
        )

    def test_customer_cannot_refund(self):

        with self.assertRaises(PermissionDenied):

            create_razorpay_refund(
                self.user,
                self.booking.pk
            )

        self.gateway.refund.assert_not_called()

        self.assertFalse(
            RazorpayRefund.objects.exists()
        )

    @override_settings(RAZORPAY_KEY_ID="rzp_live_mock")
    def test_live_mode_blocked(self):

        with self.assertRaises(NotFound):
            self.refund()

        self.sdk.assert_not_called()

        self.gateway.refund.assert_not_called()

        self.assertFalse(
            RazorpayRefund.objects.exists()
        )