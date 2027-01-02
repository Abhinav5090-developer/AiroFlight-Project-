from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from django.db.models import F, Q
import uuid

class Airport(models.Model):

    objects = models.Manager()

    airport_name = models.CharField(max_length=150)

    airport_code = models.CharField(max_length=3, unique=True)

    city = models.CharField(max_length=100)

    country = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.airport_name} ({self.airport_code})"


class Airline(models.Model):
    
    objects = models.Manager()

    airline_name = models.CharField(max_length=100)

    airline_code = models.CharField(max_length=3, unique=True)

    is_active = models.BooleanField(default=True)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.airline_name)

class Aircraft(models.Model):
    objects = models.Manager
    airline = models.ForeignKey('flights.Airline', on_delete=models.PROTECT, related_name='aircrafts')
    aircraft_name = models.CharField(max_length=100)
    registration_number = models.CharField(max_length=20, unique=True)
    total_seats = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.aircraft_name)


class AircraftImage(models.Model):
    objects = models.Manager()
    aircraft = models.ForeignKey(Aircraft, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='aircraft_images/')


class Flight(models.Model):
    objects = models.Manager()

    class Status(models.TextChoices):

        DRAFT = 'draft', 'Draft'
        SCHEDULED = 'scheduled', 'Scheduled'
        CANCELLED = 'cancelled', 'Cancelled'
        COMPLETED = 'completed', 'Completed'

    aircraft = models.ForeignKey(
        Aircraft,
        on_delete=models.PROTECT,
        related_name='flights'
    )

    flight_number = models.CharField(max_length=12)

    departure_airport = models.ForeignKey(
        'flights.Airport',
        on_delete=models.PROTECT,
        related_name='departures'
    )

    arrival_airport = models.ForeignKey(
        'flights.Airport',
        on_delete=models.PROTECT,
        related_name='arrivals'
    )

    departure_time = models.DateTimeField()

    arrival_time = models.DateTimeField()

    description = models.TextField(blank=True)

    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT
    )

    is_active = models.BooleanField(default=True)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['flight_number', 'departure_time'], name='airo_unique_flight_departure'),
            models.CheckConstraint(condition=Q(arrival_time__gt=F('departure_time')), name='airo_arrival_after_departure'),
            models.CheckConstraint(condition=~Q(departure_airport=F('arrival_airport')), name='airo_different_airports'),
        ]

    def __str__(self):
        return str(self.flight_number)


class FlightFare(models.Model):
    
    objects = models.Manager()
    class TravelClass(models.TextChoices):
        ECONOMY = 'economy', 'Economy'
        BUSINESS = 'business', 'Business'
        FIRST = 'first', 'First'

    flight = models.ForeignKey(Flight, on_delete=models.PROTECT, related_name='fares')
    travel_class = models.CharField(max_length=12, choices=TravelClass.choices)
    price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    reserved = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['flight', 'travel_class'], name='airo_unique_fare_class'),
            models.CheckConstraint(condition=Q(reserved__lte=F('capacity')), name='airo_fare_capacity'),
            models.CheckConstraint(condition=Q(price__gte=F('discount')) & Q(discount__gte=0), name='airo_fare_discount'),
        ]

    @property
    def available_seats(self):
        return self.capacity - self.reserved

    @property
    def final_price(self):
        return self.price - self.discount


class FlightCartItem(models.Model):
    objects = models.Manager()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    fare = models.ForeignKey(FlightFare, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'fare'], name='airo_unique_cart_fare')]


class SavedFlight(models.Model):
    
    objects = models.Manager()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_flights'
    )

    flight = models.ForeignKey(
        Flight,
        on_delete=models.CASCADE,
        related_name='saved_by'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['user', 'flight'],
                name='airo_unique_saved_flight'
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.flight}'

    


class FlightReservation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reference = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    total = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    # Demo confirmed reservation, no payment collected. Production needs payment/expiry workflow.
    status = models.CharField(max_length=20, default='reserved')
    

class FlightReservationItem(models.Model):
    reservation = models.ForeignKey(FlightReservation, on_delete=models.CASCADE, related_name='items')
    fare = models.ForeignKey(FlightFare, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

class Passenger(models.Model):
    objects = models.Manager()
    
    GENDER_CHOICES = [('male', 'Male'), ('female', 'Female'), ('other', 'Other')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='passengers')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    nationality = models.CharField(max_length=100)
    passport_number = models.CharField(max_length=30, blank=True)
    passport_expiry = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='passengers'
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(max_length=100)

    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    nationality = models.CharField(max_length=100)

    passport_number = models.CharField(
        max_length=30,
        blank=True
    )

    passport_expiry = models.DateField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    

