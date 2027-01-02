from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings

from wallet import test_wallet_services
from wallet.services import recharge, pay_booking

from .models import (
    Booking,
    BookingEmailNotification,
    RazorpayOrder
)

from .gateway import _settle_verified_payment
from .notifications import process_booking_email


@override_settings(
    DEBUG=True,
    AIRO_ENABLE_DEMO_WALLET=True,
    AIRO_ENABLE_BOOKING_EMAILS=True
)
class BookingEmailTests(TransactionTestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username="email_test_customer",
            email="customer@example.test",
            password="test-only-password"
        )

    @patch("bookings.notifications.send_booking_confirmation")
    def test_payment_and_email_happen_once(self, mock_send):

        mock_send.return_value = {
            "messageId": "test-message-001"
        }

        booking = (
            test_wallet_services.WalletServiceTests.make_booking(self)
        )

        recharge(
            self.user,
            booking.total_price,
            uuid4()
        )

        pay_booking(self.user, booking.pk)

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CONFIRMED
        )

        notification = BookingEmailNotification.objects.get(
            booking=booking
        )

        self.assertEqual(
            notification.state,
            BookingEmailNotification.State.QUEUED
        )

        mock_send.assert_not_called()

        pay_booking(self.user, booking.pk)

        self.assertEqual(
            BookingEmailNotification.objects.filter(
                booking=booking
            ).count(),
            1
        )

        process_booking_email(notification.pk)
        process_booking_email(notification.pk)

        notification.refresh_from_db()

        self.assertEqual(
            notification.state,
            BookingEmailNotification.State.ACCEPTED
        )

        mock_send.assert_called_once()

    @patch("bookings.notifications.send_booking_confirmation")
    def test_razorpay_queues_email_once(self, mock_send):

        booking = (
            test_wallet_services.WalletServiceTests.make_booking(self)
        )

        order = RazorpayOrder.objects.create(
            booking=booking,
            order_id="order_emailtest001",
            amount_paise=int(booking.total_price * 100),
            state=RazorpayOrder.State.CREATED
        )

        for _ in range(2):

            _settle_verified_payment(
                user=self.user,
                booking_id=booking.pk,
                order_id=order.order_id,
                payment_id="pay_emailtest001",
                amount_paise=order.amount_paise
            )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CONFIRMED
        )

        notification = BookingEmailNotification.objects.get(
            booking=booking
        )

        self.assertEqual(
            notification.state,
            BookingEmailNotification.State.QUEUED
        )

        self.assertEqual(
            BookingEmailNotification.objects.filter(
                booking=booking
            ).count(),
            1
        )

        mock_send.assert_not_called()