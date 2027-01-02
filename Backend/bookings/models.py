import uuid

from django.conf import settings
from django.db import models


def booking_reference():
    return uuid.uuid4().hex.upper()


class Booking(models.Model):

    objects = models.Manager()

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending payment'
        CONFIRMED = 'confirmed', 'Confirmed'
        CANCELLED = 'cancelled', 'Cancelled'
        EXPIRED = 'expired', 'Expired'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    fare = models.ForeignKey(
        'flights.FlightFare',
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    reference = models.CharField(
        max_length=32,
        default=booking_reference,
        unique=True,
        editable=False
    )

    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING
    )

    quantity = models.PositiveIntegerField()

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    total_price = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    flight_snapshot = models.JSONField(default=dict)

    expires_at = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ['-created_at', '-id']

        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='booking_positive_quantity'
            )
        ]

    def __str__(self):
        return str(self.reference)


class BookingPassenger(models.Model):

    objects = models.Manager()

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='passengers'
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(max_length=100)

    date_of_birth = models.DateField()

    gender = models.CharField(max_length=10)

    nationality = models.CharField(max_length=100)

    passport_number = models.CharField(
        max_length=30,
        blank=True
    )

    passport_expiry = models.DateField(
        null=True,
        blank=True
    )


class Payment(models.Model):

    objects = models.Manager()

    # Development-only simulated payment.

    booking = models.OneToOneField(
        Booking,
        on_delete=models.PROTECT,
        related_name='payment'
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default='INR'
    )

    provider = models.CharField(
        max_length=30,
        default='demo'
    )

    reference = models.CharField(
        max_length=32,
        default=booking_reference,
        unique=True,
        editable=False
    )

    created_at = models.DateTimeField(auto_now_add=True)


class SeatAssignment(models.Model):

    objects = models.Manager()

    flight = models.ForeignKey(
        'flights.Flight',
        on_delete=models.PROTECT,
        related_name='seat_assignments'
    )

    passenger = models.OneToOneField(
        BookingPassenger,
        on_delete=models.PROTECT,
        related_name='seat_assignment'
    )

    number = models.CharField(max_length=10)

    released_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=['flight', 'number'],
                condition=models.Q(
                    released_at__isnull=True
                ),
                name='unique_active_flight_seat'
            )
        ]

    def __str__(self):
        return f"{self.flight} - {self.number}"
    
class RazorpayOrder(models.Model):
    objects = models.Manager()
    
    class CheckoutMode(models.TextChoices):
            
        STANDARD = "standard", "Standard Checkout"
        PAYMENT_LINK = "payment_link", "Payment Link"
        
    checkout_mode = models.CharField(
        max_length=20,
        choices=CheckoutMode.choices,
        default=CheckoutMode.STANDARD
        )
    
    payment_link_id = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True
        )
    
    payment_link_url = models.URLField(
        max_length=500,
        blank=True,
        default=""
        )
    
    class State(models.TextChoices):
        INITIATING = "initiating","initiating"
        CREATED = "created","Order created"
        PAID = "paid", "Payment completed"
        REVIEW = "review","Needs review"
        
    booking = models.OneToOneField(
        Booking,
        on_delete = models.PROTECT,
        related_name="gateway_order"
    ) 
    
    payment_id = models.CharField(
        max_length = 64 ,
        unique = True,
        null = True , 
        blank = True
    )
    
    order_id = models.CharField(
        max_length=64,
        unique = True,
        null = True,
        blank = True
    )
    amount_paise = models.PositiveBigIntegerField()
    state = models.CharField(
        max_length = 12,
        choices = State.choices,
        default=State.INITIATING
    )
    
    created_at = models.DateTimeField (auto_now_add=True)
    updated_at = models.DateTimeField (auto_now=True)
    
    def __str__(self):
        return f"{self.order_id or 'Pending order'} - {self.state}"
    
class RazorpayRefund(models.Model):
    objects = models.Manager()

    class State(models.TextChoices):
        INITIATING = "initiating", "Initiating"
        PENDING = "pending", "Pending"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"
        REVIEW = "review", "Review Required"

    payment = models.OneToOneField(
        "Payment",
        on_delete=models.PROTECT,
        related_name="razorpay_refund"
    )

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    refund_id = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True
    )

    amount_paise = models.PositiveBigIntegerField()

    state = models.CharField(
        max_length=12,
        choices=State.choices,
        default=State.INITIATING
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_paise__gt=0),
                name="razorpay_refund_positive_amount"
            )
        ]

    def __str__(self):
        return f"{self.reference} - {self.state}"
    
    
    
    
    
class RazorpayWebhookEvent(models.Model):

    objects = models.Manager()

    class State(models.TextChoices):

        RECEIVED = "received", "Received"
        PROCESSED = "processed", "Processed"
        REVIEW = "review", "Review Required"
        IGNORED = "ignored", "Ignored"

    event_id = models.CharField(
        max_length=128,
        unique=True
    )

    event_type = models.CharField(
        max_length=64
    )

    body_sha256 = models.CharField(
        max_length=64,
        db_index=True
    )

    resource_id = models.CharField(
        max_length=64,
        blank=True
    )

    state = models.CharField(
        max_length=20,
        choices=State.choices,
        default=State.RECEIVED
    )

    received_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):

        return f"{self.event_type} - {self.state}"
    
    
class BookingEmailNotification(models.Model):

    objects = models.Manager()

    class State(models.TextChoices):
        QUEUED = "queued", "Queued"
        SENDING = "sending", "Sending"
        ACCEPTED = "accepted", "Accepted by Brevo"
        REVIEW = "review", "Needs review"
        SKIPPED = "skipped", "Skipped"

    booking = models.OneToOneField(
        Booking,
        on_delete=models.PROTECT,
        related_name="email_notification"
    )

    recipient_email = models.EmailField()

    state = models.CharField(
        max_length=20,
        choices=State.choices,
        default=State.QUEUED
    )

    message_id = models.CharField(
        max_length=255,
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Email notification {self.pk} - {self.state}"