"""From backend, run python manage.py test wallet.test_wallet_services."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from bookings.models import Booking, BookingPassenger, Payment, SeatAssignment
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from flights.models import Aircraft, Airline, Airport, Flight, FlightFare
from rest_framework.exceptions import APIException, NotFound, ValidationError

from .models import Wallet, WalletTransaction
from .services import (
    get_balance,
    pay_booking,
    recharge,
    refund_booking,
    transaction_history,
)


@override_settings(DEBUG=True, AIRO_ENABLE_DEMO_WALLET=True)
class WalletServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="wallet_customer")
        self.other = get_user_model().objects.create_user(username="other_customer")

    def test_balance_and_history_are_private(self):
        self.assertEqual(get_balance(self.user), 0)
        recharge(self.other, "300.00", uuid4())
        self.assertEqual(get_balance(self.user), 0)
        self.assertFalse(transaction_history(self.user).exists())

    def test_repeated_request_has_one_credit(self):
        key = uuid4()
        first = recharge(self.user, "1000.00", key)
        second = recharge(self.user, "1000.00", key.hex.upper())
        self.assertEqual(first.pk, second.pk)
        with self.assertRaises(ValidationError):
            recharge(self.user, "2000.00", key)
        self.assertEqual(get_balance(self.user), 1000)
        self.assertEqual(transaction_history(self.user).count(), 1)

    def test_invalid_recharges_leave_no_entries(self):
        for amount in ["-1", "0.99", "1.001", "50000.01", "NaN"]:
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                recharge(self.user, amount, uuid4())
        with self.assertRaises(ValidationError):
            recharge(self.user, "100.00", "bad-uuid")
        self.assertFalse(WalletTransaction.objects.exists())

    @override_settings(DEBUG=False)
    def test_demo_credits_disabled_outside_debug(self):
        with self.assertRaises(NotFound):
            recharge(self.user, "100.00", uuid4())
        self.assertFalse(Wallet.objects.exists())

    def make_booking(self):
        """A future domestic flight with one reserved seat, in the test database."""
        airports = [
            Airport.objects.create(
                airport_name=city, airport_code=code, city=city, country="India"
            )
            for city, code in [("Kochi", "COK"), ("Mumbai", "BOM")]
        ]
        airline = Airline.objects.create(airline_name="Example", airline_code="EX")
        aircraft = Aircraft.objects.create(
            airline=airline,
            aircraft_name="Airbus A320",
            registration_number="VT-DEMO",
            total_seats=12,
            is_active=True,
        )
        departure = timezone.now() + timedelta(days=2)
        flight = Flight.objects.create(
            aircraft=aircraft,
            flight_number="EX101",
            status="scheduled",
            departure_airport=airports[0],
            arrival_airport=airports[1],
            departure_time=departure,
            arrival_time=departure + timedelta(hours=2),
        )
        fare = FlightFare.objects.create(
            flight=flight,
            travel_class="economy",
            price=6000,
            discount=500,
            capacity=12,
            reserved=1,
        )
        booking = Booking.objects.create(
            user=self.user,
            fare=fare,
            quantity=1,
            unit_price=5500,
            total_price=5500,
            expires_at=timezone.now() + timedelta(minutes=15),
            flight_snapshot={
                "flight_number": flight.flight_number,
                "departure": "COK",
                "arrival": "BOM",
                "departure_time": flight.departure_time.isoformat(),
                "arrival_time": flight.arrival_time.isoformat(),
                "travel_class": "economy",
                "airline": airline.airline_name,
                "aircraft": aircraft.aircraft_name,
                "aircraft_id": aircraft.pk,
            },
        )
        passenger = BookingPassenger.objects.create(
            booking=booking,
            first_name="Test",
            last_name="Passenger",
            date_of_birth=date(1998, 1, 1),
            gender="other",
            nationality="Indian",
        )
        SeatAssignment.objects.create(passenger=passenger, flight=flight, number="1A")
        return booking

    def test_payment_and_refund_each_happen_once(self):
        booking = self.make_booking()
        recharge(self.user, "10000.00", uuid4())
        for _ in range(2):
            self.assertEqual(pay_booking(self.user, booking.pk).status, "confirmed")
        self.assertEqual(Payment.objects.get(booking=booking).amount, 5500)
        self.assertEqual(get_balance(self.user), 4500)
        self.assertEqual(Wallet.objects.get(key="platform").balance, 5500)
        self.assertEqual(FlightFare.objects.get(pk=booking.fare_id).reserved, 1)
        for _ in range(2):
            self.assertEqual(refund_booking(booking.pk).status, "cancelled")
        self.assertEqual(get_balance(self.user), 10000)
        self.assertEqual(Wallet.objects.get(key="platform").balance, 0)
        self.assertEqual(FlightFare.objects.get(pk=booking.fare_id).reserved, 0)
        self.assertFalse(SeatAssignment.objects.filter(released_at=None).exists())
        self.assertEqual(
            list(transaction_history(self.user).values_list("amount", flat=True)),
            [5500, -5500, 10000],
        )

    def test_insufficient_credit_keeps_reservation_pending(self):
        booking = self.make_booking()
        recharge(self.user, "5499.99", uuid4())
        with self.assertRaises(ValidationError):
            pay_booking(self.user, booking.pk)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "pending")
        self.assertEqual(get_balance(self.user), Decimal("5499.99"))
        self.assertFalse(Payment.objects.exists())

    def test_expired_booking_and_wrong_customer_cannot_pay(self):
        booking = self.make_booking()
        recharge(self.other, "6000", uuid4())
        with self.assertRaises(NotFound):
            pay_booking(self.other, booking.pk)
        recharge(self.user, "6000", uuid4())
        Booking.objects.filter(pk=booking.pk).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        with self.assertRaises(APIException):
            pay_booking(self.user, booking.pk)
        self.assertFalse(Payment.objects.exists())
        self.assertEqual(get_balance(self.user), 6000)
        self.assertEqual(get_balance(self.other), 6000)

    def test_failed_platform_credit_rolls_back_customer_debit(self):
        booking = self.make_booking()
        recharge(self.user, "6000", uuid4())
        Wallet.objects.create(key="platform", balance=Decimal("999999999999.99"))
        with self.assertRaises(ValidationError):
            pay_booking(self.user, booking.pk)
        self.assertEqual(get_balance(self.user), 6000)
        self.assertFalse(WalletTransaction.objects.filter(booking=booking).exists())
        self.assertFalse(Payment.objects.exists())
