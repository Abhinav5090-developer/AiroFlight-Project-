from datetime import timedelta

from django.conf import settings
from django.db import transaction, IntegrityError
from django.db.models import F
from django.utils import timezone

from rest_framework.exceptions import ValidationError, NotFound

from flights.models import (
    Flight,
    FlightFare,
    FlightCartItem,
    Passenger
)

from .models import (
    Booking,
    BookingPassenger,
    Payment,
    SeatAssignment
)


# ==========================================
# SEAT AVAILABILITY
# ==========================================

def get_available_seats(flight, fare):

    cabin_columns = {
        'first': 'AF',
        'business': 'ACDF',
        'economy': 'ABCDEF'
    }

    fares = {
        f.travel_class: f
        for f in FlightFare.objects.filter(
            flight=flight
        )
    }

    if sum(f.capacity for f in fares.values()) > flight.aircraft.total_seats:
        raise ValidationError(
            "Seat capacity exceeds aircraft capacity."
        )

    row = 1
    seat_numbers = []

    for travel_class, columns in cabin_columns.items():

        cabin = fares.get(travel_class)

        if cabin is None:
            continue

        if cabin.pk == fare.pk:

            seat_numbers = [
                f"{row + i // len(columns)}"
                f"{columns[i % len(columns)]}"
                for i in range(cabin.capacity)
            ]

            break

        row += (
            cabin.capacity + len(columns) - 1
        ) // len(columns)

    reserved_seats = set(
        SeatAssignment.objects.filter(
            flight=flight,
            released_at__isnull=True
        ).values_list('number', flat=True)
    )

    free_seats = [
        number for number in seat_numbers
        if number not in reserved_seats
    ]

    available_count = max(
        0,
        fare.capacity - fare.reserved
    )

    return free_seats[:available_count]


# ==========================================
# FLIGHT VALIDATION
# ==========================================

def validate_flight(flight):

    now = timezone.now()

    available = Flight.objects.filter(
        pk=flight.pk,
        status=Flight.Status.SCHEDULED,
        is_active=True,
        is_deleted=False,
        departure_time__gt=now,
        aircraft__is_active=True,
        aircraft__is_deleted=False,
        aircraft__airline__is_active=True,
        aircraft__airline__is_deleted=False,
        departure_airport__is_active=True,
        departure_airport__is_deleted=False,
        arrival_airport__is_active=True,
        arrival_airport__is_deleted=False
    ).exists()

    if not available:
        raise ValidationError(
            "Flight is not available."
        )


# ==========================================
# CREATE BOOKING
# ==========================================

@transaction.atomic
def create_booking(
    user,
    cart_item,
    passenger_ids,
    seat_numbers
):

    cart = FlightCartItem.objects.select_for_update().filter(
        pk=cart_item,
        user=user
    ).first()

    if cart is None:

        raise NotFound(
            "Cart item not found."
        )

    if len(passenger_ids) != cart.quantity:

        raise ValidationError(
            "Passenger count must equal cart quantity."
        )

    if len(set(passenger_ids)) != cart.quantity:

        raise ValidationError(
            "Duplicate passengers are not allowed."
        )

    if len(seat_numbers) != cart.quantity:

        raise ValidationError(
            "Select one seat for each passenger."
        )

    if len(set(seat_numbers)) != cart.quantity:

        raise ValidationError(
            "Duplicate seats are not allowed."
        )

    passengers = Passenger.objects.filter(
        user=user,
        pk__in=passenger_ids
    )

    passenger_mapping = {
        p.pk: p for p in passengers
    }

    if len(passenger_mapping) != cart.quantity:

        raise ValidationError(
            "One or more passengers are unavailable."
        )

    # Lock flight and fare records.

    flight = Flight.objects.select_for_update().get(
        pk=cart.fare.flight_id
    )

    fare = FlightFare.objects.select_for_update().get(
        pk=cart.fare_id
    )

    validate_flight(flight)

    if not fare.is_active:

        raise ValidationError(
            "Fare is not available."
        )

    # Validate selected seats.

    available_seats = get_available_seats(
        flight,
        fare
    )

    if not set(seat_numbers).issubset(available_seats):

        raise ValidationError(
            "One or more selected seats are unavailable."
        )

    # International passenger validation.

    international = (
        flight.departure_airport.country.strip().casefold()
        != flight.arrival_airport.country.strip().casefold()
    )

    for passenger in passenger_mapping.values():

        if passenger.date_of_birth >= timezone.localdate():

            raise ValidationError(
                "Invalid passenger date of birth."
            )

        if international:

            if (
                not passenger.passport_number
                or not passenger.passport_expiry
                or passenger.passport_expiry < flight.arrival_time.date()
            ):

                raise ValidationError(
                    "Valid passport details are required."
                )

    # Calculate the booking price.

    price = fare.price - fare.discount

    if price < 0:

        raise ValidationError(
            "Invalid fare price."
        )

    total_price = price * cart.quantity

    # Reserve the seat capacity.

    changed = FlightFare.objects.filter(
        pk=fare.pk,
        is_active=True,
        capacity__gte=F('reserved') + cart.quantity
    ).update(
        reserved=F('reserved') + cart.quantity
    )

    if changed != 1:

        raise ValidationError(
            "Not enough available seats."
        )

    now = timezone.now()

    if flight.departure_time <= now:

        raise ValidationError(
            "Flight has already departed."
        )

    # Create the booking.

    booking = Booking.objects.create(

        user=user,

        fare=fare,

        quantity=cart.quantity,

        unit_price=price,

        total_price=total_price,

        expires_at=min(
            now + timedelta(minutes=15),
            flight.departure_time
        ),

        flight_snapshot={
            'flight_number': flight.flight_number,
            'travel_class': fare.travel_class,
            'airline': flight.aircraft.airline.airline_name,
            'departure': flight.departure_airport.airport_code,
            'arrival': flight.arrival_airport.airport_code,
            'departure_time': flight.departure_time.isoformat(),
            'arrival_time': flight.arrival_time.isoformat()
        }
    )

    # Create booking passengers and assign seats.

    for passenger_id, seat_number in zip(
        passenger_ids,
        seat_numbers
    ):

        passenger = passenger_mapping[passenger_id]

        booking_passenger = BookingPassenger.objects.create(

            booking=booking,

            first_name=passenger.first_name,

            last_name=passenger.last_name,

            date_of_birth=passenger.date_of_birth,

            gender=passenger.gender,

            nationality=passenger.nationality,

            passport_number=passenger.passport_number,

            passport_expiry=passenger.passport_expiry
        )

        try:

            SeatAssignment.objects.create(

                flight=flight,

                passenger=booking_passenger,

                number=seat_number
            )

        except IntegrityError as exc:

            raise ValidationError(
                "Selected seat is already reserved."
            ) from exc

    cart.delete()

    return booking


# ==========================================
# CANCEL OR EXPIRE BOOKING
# ==========================================

@transaction.atomic
def release_pending(
    booking_id,
    user=None,
    expired=False
):

    queryset = Booking.objects.select_for_update().filter(
        pk=booking_id
    )

    if user is not None:

        queryset = queryset.filter(user=user)

    booking = queryset.first()

    if booking is None:

        raise NotFound(
            "Booking not found."
        )

    if booking.status != Booking.Status.PENDING:

        if expired:
            return booking

        raise ValidationError(
            "Only pending bookings can be cancelled."
        )

    now = timezone.now()

    if expired and booking.expires_at > now:

        return booking

    if booking.expires_at <= now:

        target = Booking.Status.EXPIRED

    else:

        target = Booking.Status.CANCELLED

    # Lock inventory before releasing seats.

    Flight.objects.select_for_update().get(
        pk=booking.fare.flight_id
    )

    changed = Booking.objects.filter(
        pk=booking.pk,
        status=Booking.Status.PENDING
    ).update(
        status=target,
        updated_at=now
    )

    if changed != 1:

        raise ValidationError(
            "Booking state changed. Retry."
        )

    released = FlightFare.objects.filter(

        pk=booking.fare_id,

        reserved__gte=booking.quantity

    ).update(

        reserved=F('reserved') - booking.quantity

    )

    if released != 1:

        raise ValidationError(
            "Seat inventory is inconsistent."
        )

    # Release actual seat assignments.

    SeatAssignment.objects.filter(

        passenger__booking=booking,

        released_at__isnull=True

    ).update(

        released_at=now

    )

    booking.refresh_from_db()

    return booking


# ==========================================
# DEMO PAYMENT
# ==========================================

@transaction.atomic
def confirm_demo(booking_id, user):

    if (
        not settings.DEBUG
        or not getattr(
            settings,
            'AIRO_ENABLE_DEMO_PAYMENT',
            False
        )
    ):

        raise NotFound(
            "Demo payment is disabled."
        )

    booking = Booking.objects.select_for_update().filter(

        pk=booking_id,

        user=user

    ).first()

    if booking is None:

        raise NotFound(
            "Booking not found."
        )

    # Prevent duplicate demo payments.

    if (
        booking.status == Booking.Status.CONFIRMED
        and Payment.objects.filter(
            booking=booking,
            provider='demo'
        ).exists()
    ):

        return booking

    if (
        booking.status != Booking.Status.PENDING
        or booking.expires_at <= timezone.now()
    ):

        raise ValidationError(
            "Booking is not awaiting payment or has expired."
        )

    flight = Flight.objects.select_for_update().get(
        pk=booking.fare.flight_id
    )

    validate_flight(flight)

    # Check that all reserved seats still exist.

    assigned_count = SeatAssignment.objects.filter(

        flight=flight,

        passenger__booking=booking,

        released_at__isnull=True

    ).count()

    if assigned_count != booking.quantity:

        raise ValidationError(
            "Booking seats are unavailable. Please rebook."
        )

    changed = Booking.objects.filter(

        pk=booking.pk,

        status=Booking.Status.PENDING,

        expires_at__gt=timezone.now()

    ).update(

        status=Booking.Status.CONFIRMED,

        updated_at=timezone.now()

    )

    if changed != 1:

        raise ValidationError(
            "Booking state changed. Retry."
        )

    Payment.objects.create(

        booking=booking,

        amount=booking.total_price,

        provider='demo'
    )

    booking.refresh_from_db()

    return booking

def get_aircraft_cabins(flight, selected_fare):
    
    

    cabin_columns = {
        'first': 'AF',
        'business': 'ACDF',
        'economy': 'ABCDEF'
    }

    fares = {
        fare.travel_class: fare
        for fare in FlightFare.objects.filter(
            flight=flight
        )
    }

    if sum(f.capacity for f in fares.values()) > flight.aircraft.total_seats:
        raise ValidationError(
            "Seat capacity exceeds aircraft capacity."
        )

    cabins = []
    row = 1

    for travel_class, columns in cabin_columns.items():

        cabin = fares.get(travel_class)

        if cabin is None:
            continue

        seat_numbers = [
            f"{row + i // len(columns)}"
            f"{columns[i % len(columns)]}"
            for i in range(cabin.capacity)
        ]

        available = (
            set(get_available_seats(flight, cabin))
            if cabin.is_active
            else set()
        )

        cabins.append({
            "travel_class": travel_class,
            "capacity": cabin.capacity,
            "columns": list(columns),
            "available_seats": len(available),
            "selectable": (
                cabin.pk == selected_fare.pk
                and cabin.is_active
            ),
            "seats": [
                {
                    "number": number,
                    "available": number in available
                }
                for number in seat_numbers
            ]
        })

        row += (
            cabin.capacity + len(columns) - 1
        ) // len(columns)

    return cabins

def get_pending_booking(user, booking_id, lock=False):

    queryset = Booking.objects.filter(
        pk=booking_id,
        user=user
    )

    if lock:
        queryset = queryset.select_for_update()

    booking = queryset.first()

    if booking is None:
        raise NotFound("Booking not found.")

    if booking.status != Booking.Status.PENDING:
        raise ValidationError(
            "Only pending bookings can change seats."
        )

    if booking.expires_at <= timezone.now():
        raise ValidationError(
            "Your reservation has expired."
        )

    if Payment.objects.filter(booking=booking).exists():
        raise ValidationError(
            "Payment has already been recorded."
        )

    return booking

def get_pending_booking_seats(user, booking_id):

    booking = get_pending_booking(user, booking_id)

    fare = booking.fare
    flight = fare.flight

    validate_flight(flight)

    if not fare.is_active:
        raise ValidationError("Fare is unavailable.")

    assignments = list(
        SeatAssignment.objects.filter(
            passenger__booking=booking,
            released_at__isnull=True
        ).select_related("passenger").order_by("passenger_id")
    )

    if len(assignments) != booking.quantity:
        raise ValidationError("Invalid seat assignment.")

    own_seats = {
        assignment.number
        for assignment in assignments
    }

    cabins = get_aircraft_cabins(flight, fare)

    for cabin in cabins:

        if cabin["selectable"]:

            for seat in cabin["seats"]:

                if seat["number"] in own_seats:
                    seat["available"] = True

            cabin["available_seats"] = sum(
                seat["available"]
                for seat in cabin["seats"]
            )

    return {
        "booking_id": booking.id,
        "travel_class": fare.travel_class,
        "quantity": booking.quantity,
        "total_price": str(booking.total_price),
        "expires_at": booking.expires_at,
        "cabins": cabins,
        "passengers": [
            {
                "id": assignment.passenger_id,
                "first_name": assignment.passenger.first_name,
                "last_name": assignment.passenger.last_name,
                "seat_number": assignment.number,
            }
            for assignment in assignments
        ]
    }
    
def change_pending_booking_seats(
    user,
    booking_id,
    assignments
):

    try:

        with transaction.atomic():

            booking = get_pending_booking(
                user,
                booking_id,
                lock=True
            )

            if hasattr(booking, "gateway_order"):
                raise ValidationError(
                    "Online payment has already been initiated."
                )

            flight = Flight.objects.select_for_update().get(
                pk=booking.fare.flight_id
            )

            fare = FlightFare.objects.select_for_update().get(
                pk=booking.fare_id
            )

            validate_flight(flight)

            if not fare.is_active:
                raise ValidationError("Fare is unavailable.")

            if booking.expires_at <= timezone.now():
                raise ValidationError("Reservation has expired.")

            current = list(
                SeatAssignment.objects.select_for_update().filter(
                    passenger__booking=booking,
                    flight=flight,
                    released_at__isnull=True
                )
            )

            if len(current) != booking.quantity:
                raise ValidationError("Invalid seat assignment.")

            proposed = {
                item["passenger_id"]: item["seat_number"]
                for item in assignments
            }

            passenger_ids = {
                assignment.passenger_id
                for assignment in current
            }

            if (
                len(assignments) != booking.quantity
                or set(proposed) != passenger_ids
            ):
                raise ValidationError(
                    "Select a seat for every booking passenger."
                )

            new_seats = set(proposed.values())

            if len(new_seats) != booking.quantity:
                raise ValidationError(
                    "Duplicate seats are not allowed."
                )

            own_seats = {
                assignment.number
                for assignment in current
            }

            cabins = get_aircraft_cabins(flight, fare)

            cabin = next(
                (c for c in cabins if c["selectable"]),
                None
            )

            if cabin is None:
                raise ValidationError("Cabin unavailable.")

            allowed_seats = {
                seat["number"]
                for seat in cabin["seats"]
                if seat["available"]
                or seat["number"] in own_seats
            }

            if not new_seats.issubset(allowed_seats):
                raise ValidationError(
                    "One or more selected seats are unavailable."
                )

            # Release the old assignments inside the transaction.

            SeatAssignment.objects.filter(
                pk__in=[a.pk for a in current]
            ).update(released_at=timezone.now())

            # Assign the new seats.

            for assignment in current:

                assignment.number = proposed[
                    assignment.passenger_id
                ]

                assignment.released_at = None

                assignment.save(
                    update_fields=["number", "released_at"]
                )

            booking.save(update_fields=["updated_at"])

        return booking

    except IntegrityError as exc:
        raise ValidationError(
            "The selected seat is no longer available."
        ) from exc