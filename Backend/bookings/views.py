from django.db import transaction 
from django.conf import settings
from decimal import Decimal
from adminpanel.permissions import IsSuperAdmin
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, filters
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView
from flights.models import Passenger,FlightCartItem,FlightFare
from .models import Booking,SeatAssignment
from .serializers import PassengerSerializer, BookingSerializer, BookingCreateSerializer,SeatAvailabilitySerializer
from .services import create_booking, release_pending, confirm_demo
from django.utils.decorators import method_decorator
from .gateway import verify_razorpay_payment
from .serializers import RazorpayVerifySerializer
from .gateway import create_razorpay_payment_link
from .gateway import create_razorpay_order
from .refunds import reconcile_razorpay_refund
from .models import RazorpayRefund
from django.core import signing
from .refunds import create_razorpay_refund
from rest_framework.permissions import AllowAny
from rest_framework.parsers import JSONParser
from .services import get_aircraft_cabins

from .gateway import verify_razorpay_payment_link


from .webhooks import (
    receive_webhook,
    process_payment_webhook,
    process_refund_webhook,
)

from .services import (
    get_pending_booking_seats,
    change_pending_booking_seats
)

from .serializers import SeatChangeSerializer

from .models import RazorpayWebhookEvent

from django.http import FileResponse
from .tickets import generate_ticket_pdf

class PassengerListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PassengerSerializer

    def get_queryset(self):
        return Passenger.objects.filter(user=self.request.user).order_by('-id')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PassengerDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PassengerSerializer
    http_method_names = ['get', 'patch', 'delete', 'options']

    def get_queryset(self):
        return Passenger.objects.filter(user=self.request.user)


class BookingListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingSerializer

    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = create_booking(request.user, **serializer.validated_data)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)
    
    def get_queryset(self):
    
        return (
            Booking.objects
            .filter(user=self.request.user)
            .prefetch_related('passengers')
            .select_related('payment')
            .order_by('-created_at', '-id')
        )

class BookingDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingSerializer

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).prefetch_related('passengers').select_related('payment')


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        return Response(BookingSerializer(release_pending(pk, user=request.user)).data)


class DemoPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not settings.DEBUG or not getattr(settings, 'AIRO_ENABLE_DEMO_PAYMENT', False):
            raise NotFound()
        return Response(BookingSerializer(confirm_demo(pk, request.user)).data)


class TicketView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = Booking.objects.filter(pk=pk, user=request.user).first()
        if booking is None:
            raise NotFound()
        if booking.status != Booking.Status.CONFIRMED:
            raise ValidationError('Ticket is available only for confirmed bookings.')
        return Response({'ticket_type': 'DEMO - not valid for travel', 'booking_reference': booking.reference,
            'flight': booking.flight_snapshot, 'passengers': [{'name': f'{p.first_name} {p.last_name}'} for p in booking.passengers.all()]})


class IsBookingAdmin(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u.is_authenticated and u.is_active and u.is_staff and u.is_superuser)


class AdminBookingListView(generics.ListAPIView):
    permission_classes = [IsBookingAdmin]
    serializer_class = BookingSerializer
    queryset = Booking.objects.all().prefetch_related('passengers').select_related('payment')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['reference', 'status', 'user__username']
    ordering_fields = ['created_at', 'total_price', 'status']


class AdminBookingDetailView(generics.RetrieveAPIView):
    permission_classes = [IsBookingAdmin]
    serializer_class = BookingSerializer
    queryset = Booking.objects.all().prefetch_related('passengers').select_related('payment')

class CustomerSeatAvailabilityView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        cart = get_object_or_404(
            FlightCartItem,
            pk=pk,
            user=request.user
        )

        fare = cart.fare
        flight = fare.flight

        if (
            flight.is_deleted
            or not flight.is_active
            or flight.status != 'scheduled'
            or flight.departure_time <= timezone.now()
            or not fare.is_active
        ):
            raise ValidationError(
                "Flight or fare is unavailable."
            )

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

        row = 1
        seat_numbers = []

        for travel_class, columns in cabin_columns.items():

            cabin = fares.get(travel_class)

            if cabin is None:
                continue

            if cabin.id == fare.id:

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

        available_count = min(
            len(free_seats),
            max(0, fare.capacity - fare.reserved)
        )

        available_seats = set(
            free_seats[:available_count]
        )

        seats = [
            {
                'number': number,
                'available': number in available_seats
            }
            for number in seat_numbers
        ]

        serializer = SeatAvailabilitySerializer(
            seats,
            many=True
        )

        return Response({
            'flight': flight.flight_number,
            'travel_class': fare.travel_class,
            'capacity': fare.capacity,
            'available_seats': available_count,
            'seats': serializer.data,
            "cabins": get_aircraft_cabins(flight, fare),
        })

@method_decorator(
    transaction.non_atomic_requests,
    name="dispatch"
)
class RazorpayOrderCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        order = create_razorpay_order(
            user=request.user,
            booking_id=pk
        )

        return Response(order)

class RazorpayVerifyView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        serializer = RazorpayVerifySerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        booking = verify_razorpay_payment(
            user=request.user,
            booking_id=pk,
            **serializer.validated_data
        )

        return Response({
            "message": "Razorpay test payment verified.",
            "booking_id": booking.pk,
            "booking_status": booking.status,
            "amount_paid": str(booking.total_price),
            "currency": "INR",
            "test_mode": True
        })
@method_decorator(
    transaction.non_atomic_requests,
    name="dispatch"
)
class RazorpayPaymentLinkCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if not getattr(
            settings,
            "AIRO_ENABLE_RAZORPAY_PAYMENT_LINK_TEST",
            False
        ):
            raise NotFound(
                "Payment link creation is disabled."
            )

        result = create_razorpay_payment_link(
            user=request.user,
            booking_id=pk
        )

        return Response(result)
    
@method_decorator(transaction.non_atomic_requests, name="dispatch")
class AdminRazorpayRefundView(APIView):

    permission_classes = [IsSuperAdmin]

    def post(self, request, pk):

        refund = create_razorpay_refund(
            admin=request.user,
            booking_id=pk
        )

        if refund.state == RazorpayRefund.State.PROCESSED:
            response_status = status.HTTP_200_OK

        elif refund.state in [
            RazorpayRefund.State.FAILED,
            RazorpayRefund.State.REVIEW
        ]:
            response_status = status.HTTP_409_CONFLICT

        else:
            response_status = status.HTTP_202_ACCEPTED

        return Response(
            {
                "booking_id": pk,
                "refund_id": refund.refund_id,
                "refund_status": refund.state,
                "amount": f"{refund.amount_paise / 100:.2f}",
                "currency": "INR",
                "test_mode": True,
            },
            status=response_status
        )

class AdminRazorpayRefundStatusView(APIView):

    permission_classes = [IsSuperAdmin]

    def post(self, request, pk):

        refund = reconcile_razorpay_refund(
            admin=request.user,
            booking_id=pk
        )

        return Response(
            {
                "booking_id": pk,
                "booking_status": refund.payment.booking.status,
                "refund_id": refund.refund_id,
                "refund_status": refund.state,
                "amount": f"{Decimal(refund.amount_paise) / 100:.2f}",
                "currency": "INR",
                "test_mode": True,
            },
            status=status.HTTP_200_OK
        )

@method_decorator(
    transaction.non_atomic_requests,
    name="dispatch"
)
class RazorpayWebhookView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    parser_classes = []

    def post(self, request):

        event, created = receive_webhook(
            raw_body=request.body,
            signature=request.headers.get(
                "X-Razorpay-Signature", ""
            ),
            event_id=request.headers.get(
                "X-Razorpay-Event-Id", ""
            ),
        )

        event = process_payment_webhook(event.pk)

        event = process_refund_webhook(event.pk)

        response_status = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if event.state == RazorpayWebhookEvent.State.RECEIVED
            else status.HTTP_200_OK
        )

        return Response(
            {
                "event_id": event.event_id,
                "event_type": event.event_type,
                "state": event.state,
                "duplicate": not created,
            },
            status=response_status
        )
        

class TicketPDFView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        booking = get_object_or_404(
            Booking,
            pk=pk,
            user=request.user
        )

        pdf = generate_ticket_pdf(booking)

        response = FileResponse(
            pdf,
            as_attachment=True,
            filename=f"AiroFlight-{booking.reference}.pdf",
            content_type="application/pdf"
        )

        response["Cache-Control"] = "private, no-store"

        return response
    
class PendingBookingSeatView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        data = get_pending_booking_seats(
            request.user,
            pk
        )

        return Response(data)

    def patch(self, request, pk):

        serializer = SeatChangeSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        booking = change_pending_booking_seats(
            request.user,
            pk,
            serializer.validated_data["assignments"]
        )

        return Response({
            "detail": "Seats updated successfully.",
            "booking_id": booking.id
        })

class RazorpayPaymentLinkVerifyView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        result = verify_razorpay_payment_link(
            user=request.user,
            booking_id=pk
        )

        return Response(result)
    
    

class DemoQRCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if not settings.DEBUG or not getattr(
            settings, 'AIRO_ENABLE_DEMO_PAYMENT', False
        ):
            raise NotFound()

        booking = get_object_or_404(
            Booking,
            pk=pk,
            user=request.user
        )

        if booking.status != Booking.Status.PENDING:
            raise ValidationError('Booking is not pending.')

        if booking.expires_at and booking.expires_at <= timezone.now():
            raise ValidationError('Booking has expired.')

        token = signing.dumps(
            {
                'booking_id': booking.pk,
                'user_id': request.user.pk,
            },
            salt='airoflight.demo-qr'
        )

        return Response({
            'booking_id': booking.pk,
            'amount': str(booking.total_price),
            'currency': 'INR',
            'token': token,
            'expires_in': 120,
            'demo': True,
        })