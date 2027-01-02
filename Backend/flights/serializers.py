from rest_framework import serializers
from .models import Airport,Airline,Aircraft,AircraftImage,Flight,SavedFlight
from django.db import transaction
from .models import FlightFare
from django.utils import timezone
from .models import FlightCartItem





class AirportListSerializer(serializers.ListSerializer):

    def validate(self, attrs):
        seen_codes = set()
        duplicate_codes = set()

        for airport in attrs:

            code = airport.get('airport_code')

            if code is None:
                continue

            code = code.strip().upper()

            if code in seen_codes:
                duplicate_codes.add(code)

            seen_codes.add(code)

        if duplicate_codes:
            codes = ', '.join(sorted(duplicate_codes))

            raise serializers.ValidationError(
                f"Airport codes must be unique in a batch. Duplicates: {codes}."
            )

        return attrs

    def update(self, instance, validated_data):

        airport_mapping = {
            airport.id: airport for airport in instance
        }

        updated_airports = []

        with transaction.atomic():

            for item in validated_data:

                data = item.copy()

                airport_id = data.pop('id')

                airport = airport_mapping.get(airport_id)

                if airport is None:
                    raise serializers.ValidationError({
                        "id": f"Airport {airport_id} not found."
                    })

                serializer = AirportSerializer(
                    airport,
                    data=data,
                    partial=True
                )

                serializer.is_valid(raise_exception=True)

                updated_airports.append(serializer.save())

        return updated_airports

class AirportSerializer(serializers.ModelSerializer):

    airport_code = serializers.CharField(max_length=3)

    class Meta:
        model = Airport
        list_serializer_class = AirportListSerializer

        fields = [
            'id',
            'airport_name',
            'airport_code',
            'city',
            'country',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'is_deleted',
            'created_at',
            'updated_at'
        ]

    def validate_airport_code(self, value):

        value = value.strip().upper()

        if (
            len(value) != 3
            or not value.isascii()
            or not value.isalpha()
        ):
            raise serializers.ValidationError(
                "Airport code must contain 3 English letters."
            )

        queryset = Airport.objects.filter(
            airport_code__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Airport code already exists."
            )

        return value

class AirportStatusSerializer(serializers.ModelSerializer):
    
    class Meta : 
        model = Airport 
        fields = ['is_active']
        
class AirlineSerializer(serializers.ModelSerializer):

    class Meta:
        model = Airline

        fields = [
            'id',
            'airline_name',
            'airline_code',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at',
        ]

    def validate_airline_code(self, value):

        return value.strip().upper()
    

    
class AirlineStatusSerializer(serializers.ModelSerializer):

    class Meta:
        model = Airline
        fields = ['is_active']
        
    def validate_airline_code(self, value):

        value = value.strip().upper()

        queryset = Airline.objects.filter(
            airline_code__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
            pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
            "Airline code already exists."
            )

        return value
    

class AircraftSerializer(serializers.ModelSerializer):

    class Meta:
        model = Aircraft

        fields = '__all__'

        read_only_fields = [
            'id',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at',
        ]

    def validate_registration_number(self, value):
        return value.strip().upper()

    def validate_total_seats(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Total seats must be greater than zero."
            )
        return value

    def validate_airline(self, value):
        if value.is_deleted or not value.is_active:
            raise serializers.ValidationError(
                "Please select an active airline."
            )
        return value



class AircraftImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = AircraftImage

        fields = [
            'id',
            'aircraft',
            'image',
        ]

        read_only_fields = [
            'id',
            'aircraft',
        ]
class FlightSerializer(serializers.ModelSerializer):

    airline_name = serializers.CharField(
        source='aircraft.airline.airline_name',
        read_only=True
    )

    aircraft_name = serializers.CharField(
        source='aircraft.aircraft_name',
        read_only=True
    )

    departure_airport_name = serializers.CharField(
        source='departure_airport.airport_name',
        read_only=True
    )

    arrival_airport_name = serializers.CharField(
        source='arrival_airport.airport_name',
        read_only=True
    )

    class Meta:

        model = Flight

        fields = [
            'id',
            'aircraft',
            'aircraft_name',
            'airline_name',
            'flight_number',
            'departure_airport',
            'departure_airport_name',
            'arrival_airport',
            'arrival_airport_name',
            'departure_time',
            'arrival_time',
            'description',
            'status',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at',
        ]

    def validate_flight_number(self, value):

        return value.strip().upper()

    def validate(self, attrs):

        aircraft = attrs.get(
            'aircraft',
            getattr(self.instance, 'aircraft', None)
        )

        departure_airport = attrs.get(
            'departure_airport',
            getattr(self.instance, 'departure_airport', None)
        )

        arrival_airport = attrs.get(
            'arrival_airport',
            getattr(self.instance, 'arrival_airport', None)
        )

        departure_time = attrs.get(
            'departure_time',
            getattr(self.instance, 'departure_time', None)
        )

        arrival_time = attrs.get(
            'arrival_time',
            getattr(self.instance, 'arrival_time', None)
        )

        flight_status = attrs.get(
            'status',
            getattr(self.instance, 'status', Flight.Status.DRAFT)
        )

        # Aircraft availability validation

        if aircraft:

            if aircraft.is_deleted or not aircraft.is_active:

                raise serializers.ValidationError({
                    'aircraft': 'Please select an active aircraft.'
                })

            if aircraft.airline.is_deleted or not aircraft.airline.is_active:

                raise serializers.ValidationError({
                    'aircraft': 'The selected airline is inactive or deleted.'
                })

        # Departure airport validation

        if departure_airport:

            if departure_airport.is_deleted or not departure_airport.is_active:

                raise serializers.ValidationError({
                    'departure_airport': 'Please select an active departure airport.'
                })

        # Arrival airport validation

        if arrival_airport:

            if arrival_airport.is_deleted or not arrival_airport.is_active:

                raise serializers.ValidationError({
                    'arrival_airport': 'Please select an active arrival airport.'
                })

        # Different airport validation

        if departure_airport == arrival_airport:

            raise serializers.ValidationError({
                'arrival_airport':
                    'Departure and arrival airports must be different.'
            })

        # Flight timing validation

        if departure_time and arrival_time:

            if arrival_time <= departure_time:

                raise serializers.ValidationError({
                    'arrival_time':
                        'Arrival time must be after departure time.'
                })

        # Scheduling conflict validation

        if (
            aircraft
            and departure_time
            and arrival_time
            and flight_status in [
                Flight.Status.DRAFT,
                Flight.Status.SCHEDULED
            ]
        ):

            overlapping_flights = Flight.objects.filter(
                aircraft=aircraft,
                is_deleted=False,
                status__in=[
                    Flight.Status.DRAFT,
                    Flight.Status.SCHEDULED
                ],
                departure_time__lt=arrival_time,
                arrival_time__gt=departure_time
            )

            if self.instance:

                overlapping_flights = overlapping_flights.exclude(
                    pk=self.instance.pk
                )

            if overlapping_flights.exists():

                raise serializers.ValidationError({
                    'aircraft':
                        'This aircraft is already assigned to another flight during this time.'
                })
                    # Past departure time validation

            if (
                departure_time
                and flight_status in [
                Flight.Status.DRAFT,
                Flight.Status.SCHEDULED
            ]
            and (
                self.instance is None
                or 'departure_time' in attrs
                or 'status' in attrs
            )
        ):

                if departure_time <= timezone.now():

                        raise serializers.ValidationError({
                            'departure_time':
                            'Departure time must be in the future.'
            })

        return attrs

class FlightFareSerializer(serializers.ModelSerializer):

    available_seats = serializers.IntegerField(
        read_only=True
    )

    final_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    class Meta:

        model = FlightFare

        fields = [
            'id',
            'flight',
            'travel_class',
            'price',
            'discount',
            'final_price',
            'capacity',
            'reserved',
            'available_seats',
            'is_active',
        ]

        read_only_fields = [
            'id',
            'flight',
            'reserved',
            'available_seats',
            'final_price',
        ]

    def validate(self, attrs):

        price = attrs.get(
            'price',
            getattr(self.instance, 'price', 0)
        )

        discount = attrs.get(
            'discount',
            getattr(self.instance, 'discount', 0)
        )

        capacity = attrs.get(
            'capacity',
            getattr(self.instance, 'capacity', 0)
        )

        reserved = getattr(self.instance, 'reserved', 0)

        if discount > price:

            raise serializers.ValidationError({
                'discount': 'Discount cannot exceed the ticket price.'
            })

        if capacity < reserved:

            raise serializers.ValidationError({
                'capacity': 'Capacity cannot be less than reserved seats.'
            })
        if price <= 0:

            raise serializers.ValidationError({
                'price': 'Price must be greater than zero.'
            })

        if discount < 0:

            raise serializers.ValidationError({
                'discount': 'Discount cannot be negative.'
            })

        if capacity <= 0:

            raise serializers.ValidationError({
                'capacity': 'Capacity must be greater than zero.'
            })

        return attrs
class FlightStatusSerializer(serializers.ModelSerializer):

    class Meta:

        model = Flight

        fields = ['is_active']
class FlightFareStatusSerializer(serializers.ModelSerializer):

    class Meta:

        model = FlightFare

        fields = ['is_active']
        
#user flight searching 
class FlightSearchSerializer(serializers.Serializer):

    departure_airport = serializers.PrimaryKeyRelatedField(
        queryset=Airport.objects.filter(
            is_active=True,
            is_deleted=False
        )
    )

    arrival_airport = serializers.PrimaryKeyRelatedField(
        queryset=Airport.objects.filter(
            is_active=True,
            is_deleted=False
        )
    )

    departure_date = serializers.DateField()

    passengers = serializers.IntegerField(
        min_value=1,
        max_value=9,
        default=1
    )

    travel_class = serializers.ChoiceField(
        choices=['economy', 'business', 'first'],
        default='economy'
    )
    
    airline = serializers.PrimaryKeyRelatedField(
        queryset=Airline.objects.filter(
            is_active=True,
            is_deleted=False
        ),
        required=False
    )

    min_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False
    )

    max_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False
    )

    ordering = serializers.ChoiceField(
        choices=[
            'price',
            '-price',
            'departure_time',
            '-departure_time',
            'duration'
        ],
        default='departure_time'
    )
    def validate(self, attrs):
        """Validate flight search parameters."""

        if attrs['departure_airport'] == attrs['arrival_airport']:

            raise serializers.ValidationError({
                'arrival_airport':
                    'Departure and arrival airports must be different.'
            })

        min_price = attrs.get('min_price')
        max_price = attrs.get('max_price')

        if min_price is not None and max_price is not None:

            if min_price > max_price:

                raise serializers.ValidationError({
                    'max_price':
                        'Maximum price cannot be less than minimum price.'
                })

        return attrs
    
class CustomerFlightSerializer(serializers.ModelSerializer):

    airline_name = serializers.CharField(
        source='aircraft.airline.airline_name',
        read_only=True
    )

    aircraft_name = serializers.CharField(
        source='aircraft.aircraft_name',
        read_only=True
    )

    departure_airport_name = serializers.CharField(
        source='departure_airport.airport_name',
        read_only=True
    )

    departure_airport_code = serializers.CharField(
        source='departure_airport.airport_code',
        read_only=True
    )

    arrival_airport_name = serializers.CharField(
        source='arrival_airport.airport_name',
        read_only=True
    )

    arrival_airport_code = serializers.CharField(
        source='arrival_airport.airport_code',
        read_only=True
    )

    duration = serializers.SerializerMethodField()

    fares = serializers.SerializerMethodField()

    class Meta:

        model = Flight

        fields = [
            'id',
            'flight_number',
            'airline_name',
            'aircraft_name',
            'departure_airport_name',
            'departure_airport_code',
            'arrival_airport_name',
            'arrival_airport_code',
            'departure_time',
            'arrival_time',
            'duration',
            'description',
            'fares',
        ]

        read_only_fields = fields

    def get_duration(self, obj):
        """Calculate the total flight duration."""

        duration = obj.arrival_time - obj.departure_time

        total_minutes = int(
            duration.total_seconds() // 60
        )

        hours, minutes = divmod(total_minutes, 60)

        return f'{hours}h {minutes}m'

    def get_fares(self, obj):
        """Return available fares matching the search."""

        fares = getattr(obj, 'matching_fares', None)

        if fares is None:

            fares = obj.fares.filter(is_active=True)

            travel_class = self.context.get('travel_class')

            if travel_class:
                fares = fares.filter(
                    travel_class=travel_class
                )

        return FlightFareSerializer(
            fares,
            many=True
        ).data

class SavedFlightSerializer(serializers.ModelSerializer):

    flight_details = CustomerFlightSerializer(
        source='flight',
        read_only=True
    )

    class Meta:

        model = SavedFlight

        fields = [
            'id',
            'flight',
            'flight_details',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'flight_details',
            'created_at',
        ]

    def validate_flight(self, value):
        """Validate whether the flight is available."""

        if (
            value.is_deleted
            or not value.is_active
            or value.status != Flight.Status.SCHEDULED
            or value.departure_time <= timezone.now()
        ):

            raise serializers.ValidationError(
                'This flight is not available.'
            )

        return value

class FlightCartItemSerializer(serializers.ModelSerializer):

    fare_details = FlightFareSerializer(
        source='fare',
        read_only=True
    )

    flight_details = CustomerFlightSerializer(
        source='fare.flight',
        read_only=True
    )

    total_price = serializers.SerializerMethodField()

    class Meta:

        model = FlightCartItem

        fields = [
            'id',
            'fare',
            'fare_details',
            'flight_details',
            'quantity',
            'total_price',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'fare_details',
            'flight_details',
            'total_price',
            'created_at',
        ]

    def get_total_price(self, obj):
        """Calculate the total cart item price."""

        return str(
            obj.fare.final_price * obj.quantity
        )
    def validate(self, attrs):
        """Validate flight availability and passenger quantity."""

        fare = attrs.get(
            'fare',
            getattr(self.instance, 'fare', None)
        )

        quantity = attrs.get(
            'quantity',
            getattr(self.instance, 'quantity', 1)
        )

        if not fare.is_active:

            raise serializers.ValidationError({
                'fare': 'This fare is not available.'
            })

        flight = fare.flight

        if (
            flight.is_deleted
            or not flight.is_active
            or flight.status != Flight.Status.SCHEDULED
        ):

            raise serializers.ValidationError({
                'fare': 'This flight is not available.'
            })

        if flight.departure_time <= timezone.now():

            raise serializers.ValidationError({
                'fare': 'This flight has already departed.'
            })

        if (
            not flight.aircraft.is_active
            or flight.aircraft.is_deleted
            or not flight.aircraft.airline.is_active
            or flight.aircraft.airline.is_deleted
            or not flight.departure_airport.is_active
            or flight.departure_airport.is_deleted
            or not flight.arrival_airport.is_active
            or flight.arrival_airport.is_deleted
        ):

            raise serializers.ValidationError({
                'fare': 'This flight is currently unavailable.'
            })

        if quantity > fare.available_seats:

            raise serializers.ValidationError({
                'quantity':
                    f'Only {fare.available_seats} seats are available.'
            })

        return attrs
    
class AircraftStatusSerializer(serializers.ModelSerializer):

    class Meta:
        model = Aircraft
        fields = ['is_active']

