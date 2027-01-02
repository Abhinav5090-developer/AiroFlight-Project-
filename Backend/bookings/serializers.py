from django.utils import timezone
from rest_framework import serializers
from flights.models import Passenger
from .models import Booking, BookingPassenger, Payment


class PassengerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Passenger
        fields = ['id', 'first_name', 'last_name', 'date_of_birth', 'gender', 'nationality', 'passport_number', 'passport_expiry', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {'passport_number': {'write_only': True}}

    def validate_date_of_birth(self, value):
        if value >= timezone.localdate():
            raise serializers.ValidationError('Date of birth must be in the past.')
        return value

    def validate(self, attrs):
        number = attrs.get('passport_number', getattr(self.instance, 'passport_number', ''))
        expiry = attrs.get('passport_expiry', getattr(self.instance, 'passport_expiry', None))
        if bool(number) != bool(expiry):
            raise serializers.ValidationError('Provide both passport number and expiry, or neither.')
        return attrs


class BookingCreateSerializer(serializers.Serializer):

    cart_item = serializers.IntegerField(
        min_value=1
    )

    passenger_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1,
        max_length=9
    )

    seat_numbers = serializers.ListField(
        child=serializers.RegexField(
            regex=r'^[1-9][0-9]{0,8}[A-F]$'
        ),
        min_length=1,
        max_length=9
    )

    def validate(self, attrs):

        passenger_ids = attrs['passenger_ids']
        seat_numbers = attrs['seat_numbers']

        if len(passenger_ids) != len(seat_numbers):

            raise serializers.ValidationError(
                "Each passenger must have one seat."
            )

        if len(set(passenger_ids)) != len(passenger_ids):

            raise serializers.ValidationError(
                "Duplicate passengers are not allowed."
            )

        if len(set(seat_numbers)) != len(seat_numbers):

            raise serializers.ValidationError(
                "Duplicate seats are not allowed."
            )

        return attrs

    def create(self, validated_data):

        raise NotImplementedError(
            "Booking creation is handled by services.py."
        )

    def update(self, instance, validated_data):

        raise NotImplementedError(
            "Booking updates are not supported."
        )

class BookingPassengerSerializer(serializers.ModelSerializer):

    seat_number = serializers.CharField(
        source='seat_assignment.number',
        read_only=True,
        default=None
    )

    class Meta:

        model = BookingPassenger

        fields = [
            'id',
            'first_name',
            'last_name',
            'date_of_birth',
            'gender',
            'nationality',
            'seat_number'
        ]

        read_only_fields = fields


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['reference', 'amount', 'currency', 'provider', 'created_at']


class BookingSerializer(serializers.ModelSerializer):
    passengers = BookingPassengerSerializer(many=True, read_only=True)
    payment = PaymentSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = ['id', 'reference', 'fare', 'status', 'quantity', 'unit_price', 'total_price', 'flight_snapshot', 'expires_at', 'created_at', 'passengers', 'payment']
        read_only_fields = fields

class SeatAvailabilitySerializer(serializers.Serializer):

    number = serializers.CharField(read_only=True)

    available = serializers.BooleanField(read_only=True)

    def create(self, validated_data):
        raise NotImplementedError(
            "Seat creation is not supported."
        )

    def update(self, instance, validated_data):
        raise NotImplementedError(
            "Seat updates are not supported."
        )

class RazorpayVerifySerializer(serializers.Serializer):

    razorpay_order_id = serializers.RegexField(
        r"^order_[A-Za-z0-9]{1,58}$"
    )

    razorpay_payment_id = serializers.RegexField(
        r"^pay_[A-Za-z0-9]{1,60}$"
    )

    razorpay_signature = serializers.RegexField(
        r"^[a-fA-F0-9]{64}$"
    )

    def create(self, validated_data):

        raise TypeError(
            "Payment verification is handled by gateway.py."
        )

    def update(self, instance, validated_data):

        raise TypeError(
            "Updating payments through this serializer is unsupported."
        )
        
        
class SeatChangeItemSerializer(serializers.Serializer):

    passenger_id = serializers.IntegerField(
        min_value=1
    )

    seat_number = serializers.RegexField(
        regex=r"^[1-9]\d{0,8}[A-F]$",
        max_length=10
    )

    def create(self, validated_data):
        raise NotImplementedError(
            "Seat creation is not supported."
        )

    def update(self, instance, validated_data):
        raise NotImplementedError(
            "Seat updates are handled by the booking service."
        )


class SeatChangeSerializer(serializers.Serializer):

    assignments = SeatChangeItemSerializer(
        many=True,
        allow_empty=False
    )

    def create(self, validated_data):
        raise NotImplementedError(
            "Seat creation is not supported."
        )

    def update(self, instance, validated_data):
        raise NotImplementedError(
            "Seat updates are handled by the booking service."
        )