from django.db import transaction,IntegrityError
from django.db.models import Sum, F,Prefetch , DecimalField,ExpressionWrapper
from rest_framework import filters, generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import ValidationError
from django.utils import timezone


from .models import Airport, Airline, Aircraft, AircraftImage,Flight,FlightFare,SavedFlight, FlightCartItem
from .pagination import AirportPagination, AircraftPagination
from .serializers import (
    AirportStatusSerializer,
    AirportSerializer,
    AircraftSerializer,
    AircraftImageSerializer,
    FlightFareSerializer,
    FlightFareStatusSerializer,
    FlightSearchSerializer,
    CustomerFlightSerializer,
    SavedFlightSerializer,
    FlightCartItemSerializer,
    AircraftStatusSerializer, 
)
from .serializers import AirlineSerializer, AirlineStatusSerializer
from dashboard.permissions import IsSuperAdmin
from .serializers import FlightSerializer,FlightStatusSerializer
from .pagination import FlightPagination,CustomerFlightPagination

from django.shortcuts import get_object_or_404


class AdminAirportListCreateView(generics.ListCreateAPIView):

    queryset = Airport.objects.filter(is_deleted=False).order_by("-created_at", "-id")

    serializer_class = AirportSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = AirportPagination

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "airport_name",
        "airport_code",
        "city",
        "country",
    ]
    ordering_fields = ["airport_name", "airport_code", "city", "created_at"]
    ordering = ["-created_at", "-id"]

    def get_serializer(self, *args, **kwargs):
        if isinstance(kwargs.get("data"), list):
            kwargs["many"] = True
        return super().get_serializer(*args, **kwargs)

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save()


class AdminAirportDetailView(generics.RetrieveUpdateAPIView):

    queryset = Airport.objects.filter(is_deleted=False)
    serializer_class = AirportSerializer
    permission_classes = [IsSuperAdmin]
    lookup_field = "pk"


class AdminAirportStatusView(generics.UpdateAPIView):
    queryset = Airport.objects.filter(is_deleted=False)
    serializer_class = AirportStatusSerializer
    permission_classes = [IsSuperAdmin]
    http_method_names = ["patch"]


class AdminAirportDeleteView(generics.DestroyAPIView):

    queryset = Airport.objects.filter(is_deleted=False)
    permission_classes = [IsSuperAdmin]

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.is_active = False
        instance.save()


class AdminAirportRestoreView(generics.GenericAPIView):

    queryset = Airport.objects.filter(is_deleted=True)
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):

        airport = self.get_object()
        airport.is_deleted = False
        airport.is_active = True

        airport.save()

        return Response(
            {"message": "Airport Restored SuccessFully....!"}, status=status.HTTP_200_OK
        )


class AdminDeletedAirportListView(generics.ListAPIView):

    queryset = Airport.objects.filter(is_deleted=True).order_by("-updated_at")

    serializer_class = AirportSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = AirportPagination

    filter_backends = [filters.SearchFilter]

    search_fields = [
        "airport_name",
        "airport_code",
        "city",
        "country",
    ]


class AdminAirlineListCreateView(generics.ListCreateAPIView):

    queryset = Airline.objects.filter(is_deleted=False).order_by("-created_at", "-id")

    serializer_class = AirlineSerializer
    permission_classes = [IsSuperAdmin]
    pagination_class = AirportPagination

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]

    search_fields = ["airline_name", "airline_code"]

    ordering_fields = ["airline_name", "airline_code", "created_at"]


class AdminAirlineDetailView(generics.RetrieveAPIView):
    queryset = Airline.objects.filter(is_deleted=False)
    serializer_class = AirlineSerializer
    permission_classes = [IsSuperAdmin]


class AdminAirlineStatusView(generics.UpdateAPIView):

    queryset = Airline.objects.filter(is_deleted=False)

    serializer_class = AirlineStatusSerializer

    permission_classes = [IsSuperAdmin]

    http_method_names = ["patch"]


class AdminAirlineDeleteView(generics.DestroyAPIView):
    queryset = Airline.objects.filter(is_deleted=False)
    permission_classes = [IsSuperAdmin]

    def perform_destroy(self, instance):

        instance.is_deleted = True
        instance.is_active = False

        instance.save()


class AdminAirlineRestoreView(generics.GenericAPIView):

    queryset = Airline.objects.filter(is_deleted=True)

    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):

        airline = self.get_object()

        airline.is_deleted = False
        airline.is_active = True

        airline.save()

        return Response(
            {"message": "Airline restored successfully"}, status=status.HTTP_200_OK
        )


class AdminDeletedAirlineListView(generics.ListAPIView):
    queryset = Airline.objects.filter(is_deleted=True).order_by("-updated_at")
    serializer_class = AirlineSerializer
    permission_classes = [IsSuperAdmin]
    pagination_class = AirportPagination
    filter_backends = [filters.SearchFilter]

    search_fields = [
        "airline_name",
        "airline_code",
    ]


class AdminAircraftListCreateView(generics.ListCreateAPIView):

    queryset = Aircraft.objects.filter(is_deleted=False).order_by("-id")

    serializer_class = AircraftSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = AircraftPagination

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]

    search_fields = [
        "aircraft_name",
        "registration_number",
        "airline__airline_name",
        "airline__airline_code",
    ]

    ordering_fields = [
        "aircraft_name",
        "registration_number",
        "total_seats",
        "created_at",
        "id",
    ]

    ordering = ["-created_at", "-id"]


class AdminAircraftDetailView(generics.RetrieveUpdateAPIView):

    queryset = Aircraft.objects.filter(is_deleted=False)

    serializer_class = AircraftSerializer

    permission_classes = [IsSuperAdmin]


class AdminAircraftDeleteView(generics.DestroyAPIView):

    queryset = Aircraft.objects.filter(is_deleted=False)

    permission_classes = [IsSuperAdmin]

    def perform_destroy(self, instance):

        instance.is_deleted = True
        instance.is_active = False

        instance.save(update_fields=["is_deleted", "is_active", "updated_at"])


class AdminAircraftRestoreView(generics.GenericAPIView):

    queryset = Aircraft.objects.filter(is_deleted=True)

    serializer_class = AircraftSerializer

    permission_classes = [IsSuperAdmin]

    def patch(self, request, *args, **kwargs):

        aircraft = self.get_object()

        aircraft.is_deleted = False

        aircraft.save(update_fields=["is_deleted", "updated_at"])

        return Response(
            {"message": "Aircraft restored successfully."}, status=status.HTTP_200_OK
        )



class AdminAircraftImageListCreateView(generics.ListCreateAPIView):

    serializer_class = AircraftImageSerializer

    permission_classes = [IsSuperAdmin]

    parser_classes = [MultiPartParser, FormParser]

    def get_aircraft(self):
        return get_object_or_404(
            Aircraft,
            pk=self.kwargs['pk'],
            is_deleted=False
        )

    def get_queryset(self):
        return AircraftImage.objects.filter(
            aircraft=self.get_aircraft()
        ).order_by('-id')

    def perform_create(self, serializer):
        serializer.save(aircraft=self.get_aircraft())


class AdminAircraftImageDeleteView(generics.DestroyAPIView):

    serializer_class = AircraftImageSerializer

    permission_classes = [IsSuperAdmin]

    lookup_url_kwarg = 'image_id'

    def get_queryset(self):
        return AircraftImage.objects.filter(
            aircraft_id=self.kwargs['pk'],
            aircraft__is_deleted=False
        )

class AdminFlightListCreateView(generics.ListCreateAPIView):

    serializer_class = FlightSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = FlightPagination

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    queryset = Flight.objects.filter(
        is_deleted=False
    ).select_related(
        'aircraft',
        'aircraft__airline',
        'departure_airport',
        'arrival_airport'
    ).order_by('-created_at', '-id')

    search_fields = [
        'flight_number',
        'aircraft__aircraft_name',
        'aircraft__airline__airline_name',
        'departure_airport__airport_name',
        'departure_airport__airport_code',
        'arrival_airport__airport_name',
        'arrival_airport__airport_code',
        'status',
    ]

    ordering_fields = [
        'flight_number',
        'departure_time',
        'arrival_time',
        'created_at',
        'status',
    ]


class AdminFlightDetailView(generics.RetrieveUpdateAPIView):

    serializer_class = FlightSerializer

    permission_classes = [IsSuperAdmin]

    queryset = Flight.objects.filter(
        is_deleted=False
    ).select_related(
        'aircraft',
        'aircraft__airline',
        'departure_airport',
        'arrival_airport'
    )
class AdminFlightStatusView(generics.UpdateAPIView):

    serializer_class = FlightStatusSerializer

    permission_classes = [IsSuperAdmin]

    http_method_names = ['patch', 'options']

    queryset = Flight.objects.filter(
        is_deleted=False
    )
class AdminFlightDeleteView(generics.DestroyAPIView):

    permission_classes = [IsSuperAdmin]

    queryset = Flight.objects.filter(
        is_deleted=False
    )

    def perform_destroy(self, instance):

        instance.is_deleted = True
        instance.is_active = False

        instance.save(
            update_fields=[
                'is_deleted',
                'is_active',
                'updated_at'
            ]
        )
class AdminFlightRestoreView(generics.GenericAPIView):

    permission_classes = [IsSuperAdmin]

    queryset = Flight.objects.filter(
        is_deleted=True
    )

    def patch(self, request, pk):  
        
        flight = self.get_object()

        flight.is_deleted = False
        flight.is_active = True

        flight.save(
            update_fields=[
                'is_deleted',
                'is_active',
                'updated_at'
            ]
        )

        return Response({
            "message": "Flight restored successfully."
        }, status=200)
        
class AdminDeletedFlightListView(generics.ListAPIView):

    serializer_class = FlightSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = FlightPagination

    queryset = Flight.objects.filter(
        is_deleted=True
    ).select_related(
        'aircraft',
        'aircraft__airline',
        'departure_airport',
        'arrival_airport'
    ).order_by('-updated_at', '-id')

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    search_fields = [
        'flight_number',
        'aircraft__aircraft_name',
        'aircraft__airline__airline_name',
        'departure_airport__airport_name',
        'arrival_airport__airport_name',
    ]

    ordering_fields = [
        'flight_number',
        'departure_time',
        'arrival_time',
        'updated_at',
    ]
class AdminFlightFareListCreateView(generics.ListCreateAPIView):

    serializer_class = FlightFareSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = None

    def get_queryset(self):

        return FlightFare.objects.filter(
            flight_id=self.kwargs['pk'],
            flight__is_deleted=False
        ).order_by('id')

    @transaction.atomic
    def perform_create(self, serializer):

        flight = get_object_or_404(
            Flight.objects.select_for_update(),
            pk=self.kwargs['pk'],
            is_deleted=False
        )

        travel_class = serializer.validated_data['travel_class']
        capacity = serializer.validated_data['capacity']

        if FlightFare.objects.filter(
            flight=flight,
            travel_class=travel_class
        ).exists():

            raise ValidationError({
                "travel_class": "This travel class already exists."
            })

        allocated_seats = FlightFare.objects.filter(
            flight=flight
        ).aggregate(
            total=Sum('capacity')
        )['total'] or 0

        if allocated_seats + capacity > flight.aircraft.total_seats:

            raise ValidationError({
                "capacity": "Capacity exceeds aircraft total seats."
            })

        serializer.save(flight=flight)
    
class AdminFlightFareDetailView(generics.RetrieveUpdateAPIView):

    serializer_class = FlightFareSerializer

    permission_classes = [IsSuperAdmin]

    lookup_url_kwarg = 'fare_id'

    def get_queryset(self):

        return FlightFare.objects.filter(
            flight_id=self.kwargs['pk'],
            flight__is_deleted=False
        )

    @transaction.atomic
    def perform_update(self, serializer):

        flight = get_object_or_404(
            Flight.objects.select_for_update(),
            pk=self.kwargs['pk'],
            is_deleted=False
        )

        fare = FlightFare.objects.select_for_update().get(
            pk=serializer.instance.pk,
            flight=flight
        )

        capacity = serializer.validated_data.get(
            'capacity',
            fare.capacity
        )

        travel_class = serializer.validated_data.get(
            'travel_class',
            fare.travel_class
        )

        if capacity < fare.reserved:

            raise ValidationError({
                "capacity": "Capacity cannot be less than reserved seats."
            })

        if FlightFare.objects.filter(
            flight=flight,
            travel_class=travel_class
        ).exclude(pk=fare.pk).exists():

            raise ValidationError({
                "travel_class": "This travel class already exists."
            })

        allocated_seats = FlightFare.objects.filter(
            flight=flight
        ).exclude(
            pk=fare.pk
        ).aggregate(
            total=Sum('capacity')
        )['total'] or 0

        if allocated_seats + capacity > flight.aircraft.total_seats:

            raise ValidationError({
                "capacity": "Capacity exceeds aircraft total seats."
            })

        serializer.instance = fare
        serializer.save()

class AdminFlightFareStatusView(generics.UpdateAPIView):

    serializer_class = FlightFareStatusSerializer

    permission_classes = [IsSuperAdmin]

    http_method_names = ['patch', 'options']

    lookup_url_kwarg = 'fare_id'

    def get_queryset(self):

        return FlightFare.objects.filter(
            flight_id=self.kwargs['pk'],
            flight__is_deleted=False
        )


class CustomerFlightSearchView(generics.GenericAPIView):

    pagination_class = CustomerFlightPagination

    serializer_class = FlightSearchSerializer

    permission_classes = [AllowAny]

    def get(self, request):
        """Search, filter and sort available flights."""

        serializer = self.get_serializer(
            data=request.query_params
        )

        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        passengers = data['passengers']
        travel_class = data['travel_class']

        airline = data.get('airline')
        min_price = data.get('min_price')
        max_price = data.get('max_price')
        ordering = data.get('ordering', 'departure_time')

        # Available fares

        available_fares = FlightFare.objects.filter(
            is_active=True,
            travel_class=travel_class,
            capacity__gte=F('reserved') + passengers
        ).annotate(
            discounted_price=ExpressionWrapper(
                F('price') - F('discount'),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2
                )
            )
        )

        # Minimum price filtering

        if min_price is not None:

            available_fares = available_fares.filter(
                discounted_price__gte=min_price
            )

        # Maximum price filtering

        if max_price is not None:

            available_fares = available_fares.filter(
                discounted_price__lte=max_price
            )

        # Flight filtering

        flights = Flight.objects.filter(
            departure_airport=data['departure_airport'],
            arrival_airport=data['arrival_airport'],
            departure_time__date=data['departure_date'],
            departure_time__gt=timezone.now(),
            status=Flight.Status.SCHEDULED,
            is_active=True,
            is_deleted=False,

            aircraft__is_active=True,
            aircraft__is_deleted=False,

            aircraft__airline__is_active=True,
            aircraft__airline__is_deleted=False,

            fares__in=available_fares

        ).select_related(
            'aircraft',
            'aircraft__airline',
            'departure_airport',
            'arrival_airport'

        ).prefetch_related(
            Prefetch(
                'fares',
                queryset=available_fares,
                to_attr='matching_fares'
            )
        )

        # Airline filtering

        if airline:

            flights = flights.filter(
                aircraft__airline=airline
            )

        # Calculated fields

        flights = flights.annotate(
            ticket_price=F('fares__price') - F('fares__discount'),
            flight_duration=F('arrival_time') - F('departure_time')
        )

        # Flight sorting

        ordering_fields = {
            'price': 'ticket_price',
            '-price': '-ticket_price',
            'departure_time': 'departure_time',
            '-departure_time': '-departure_time',
            'duration': 'flight_duration'
        }

        flights = flights.distinct().order_by(
            ordering_fields[ordering],
            'id'
        )

        # Backend pagination

        page = self.paginate_queryset(flights)

        response_serializer = CustomerFlightSerializer(
            page if page is not None else flights,
            many=True,
            context={
                'travel_class': travel_class,
                'request': request
            }
        )

        if page is not None:

            return self.get_paginated_response(
                response_serializer.data
            )

        return Response(response_serializer.data)


class CustomerFlightDetailView(generics.RetrieveAPIView):

    serializer_class = CustomerFlightSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):
        """Return available flights for customers."""

        return Flight.objects.filter(
            is_active=True,
            is_deleted=False,
            status=Flight.Status.SCHEDULED,
            departure_time__gt=timezone.now(),

            aircraft__is_active=True,
            aircraft__is_deleted=False,

            aircraft__airline__is_active=True,
            aircraft__airline__is_deleted=False,

            departure_airport__is_active=True,
            departure_airport__is_deleted=False,

            arrival_airport__is_active=True,
            arrival_airport__is_deleted=False

        ).select_related(
            'aircraft',
            'aircraft__airline',
            'departure_airport',
            'arrival_airport'

        ).prefetch_related(
            Prefetch(
                'fares',
                queryset=FlightFare.objects.filter(
                    is_active=True,
                    capacity__gt=F('reserved')
                ),
                to_attr='matching_fares'
            )
        )

class CustomerSavedFlightListCreateView(generics.ListCreateAPIView):

    serializer_class = SavedFlightSerializer

    permission_classes = [IsAuthenticated]

    pagination_class = CustomerFlightPagination

    def get_queryset(self):

        return SavedFlight.objects.filter(
            user=self.request.user

        ).select_related(
            'flight',
            'flight__aircraft',
            'flight__aircraft__airline',
            'flight__departure_airport',
            'flight__arrival_airport'

        ).order_by('-created_at')

    def perform_create(self, serializer):

        try:

            with transaction.atomic():

                serializer.save(
                    user=self.request.user
                )

        except IntegrityError as exc:
            raise ValidationError({
            'flight': 'This flight is already saved.'
    }) from exc
        
        
class CustomerSavedFlightDeleteView(generics.DestroyAPIView):

    serializer_class = SavedFlightSerializer

    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return SavedFlight.objects.filter(
            user=self.request.user
        )

class CustomerFlightCartListCreateView(generics.ListCreateAPIView):

    serializer_class = FlightCartItemSerializer

    permission_classes = [IsAuthenticated]

    pagination_class = None

    def get_queryset(self):
        """Return cart items belonging to the logged-in customer."""

        return FlightCartItem.objects.filter(
            user=self.request.user

        ).select_related(
            'fare',
            'fare__flight',
            'fare__flight__aircraft',
            'fare__flight__aircraft__airline',
            'fare__flight__departure_airport',
            'fare__flight__arrival_airport'

        ).order_by('-created_at')

    def perform_create(self, serializer):
        """Add a flight fare to the customer's cart."""

        fare = serializer.validated_data['fare']

        if FlightCartItem.objects.filter(
            user=self.request.user,
            fare=fare
        ).exists():

            raise ValidationError({
                'fare': 'This flight fare is already in your cart.'
            })

        try:

            with transaction.atomic():

                serializer.save(
                    user=self.request.user
                )

        except IntegrityError as exc:

            raise ValidationError({
                'fare': 'This flight fare is already in your cart.'
            }) from exc

class CustomerFlightCartDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = FlightCartItemSerializer

    permission_classes = [IsAuthenticated]

    http_method_names = [
        'get', 'patch', 'delete', 'options'
    ]

    def get_queryset(self):
        """Return the current customer's cart items."""

        return FlightCartItem.objects.filter(
            user=self.request.user
        ).select_related(
            'fare',
            'fare__flight'
        )

    def perform_update(self, serializer):
        """Update passenger quantity without changing fare."""

        fare = serializer.validated_data.get(
            'fare',
            serializer.instance.fare
        )

        if fare != serializer.instance.fare:

            raise ValidationError({
                'fare': 'Changing the cart fare is not allowed.'
            })

        serializer.save()

class AdminAircraftStatusView(generics.UpdateAPIView):

    queryset = Aircraft.objects.filter(
        is_deleted=False
    )

    serializer_class = AircraftStatusSerializer

    permission_classes = [IsSuperAdmin]

    http_method_names = ['patch', 'options']

class AdminDeletedAircraftListView(generics.ListAPIView):

    queryset = Aircraft.objects.filter(
        is_deleted=True
    ).order_by('-updated_at', '-id')

    serializer_class = AircraftSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = AircraftPagination

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    search_fields = [
        'aircraft_name',
        'aircraft_model',
        'registration_number',
        'airline__airline_name'
    ]

    ordering_fields = [
        'aircraft_name',
        'registration_number',
        'updated_at'
    ]

class CustomerAirportListView(generics.ListAPIView):

    serializer_class = AirportSerializer

    permission_classes = [AllowAny]

    authentication_classes = []

    pagination_class = None

    queryset = Airport.objects.filter(
        is_active=True,
        is_deleted=False
    ).order_by('city', 'airport_name')


class CustomerAirlineListView(generics.ListAPIView):

    serializer_class = AirlineSerializer

    permission_classes = [AllowAny]

    authentication_classes = []

    pagination_class = None

    queryset = Airline.objects.filter(
        is_active=True,
        is_deleted=False
    ).order_by('airline_name')