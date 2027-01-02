"""Customer and admin wallet API views."""

from django.db.models import Q, Sum, Count,Exists,OuterRef

from rest_framework import filters, generics, serializers, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination


from adminpanel.permissions import IsSuperAdmin

from .models import Wallet, WalletTransaction

from .serializers import (WalletTransactionSerializer, WalletRechargeSerializer,AdminWalletTransactionSerializer,)

from .services import (
    get_balance,
    refund_booking,
    require_demo,
    recharge,
    transaction_history,
    pay_booking,
)


# Customer wallet balance
class CustomerWalletView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        balance = get_balance(request.user)

        return Response(
            {"balance": str(balance), "currency": "INR", "demo_enabled": True},
            status=status.HTTP_200_OK,
        )


# Wallet pagination
class WalletPagination(PageNumberPagination):

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


# Admin customer wallet serializer
class AdminWalletSerializer(serializers.ModelSerializer):

    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:

        model = Wallet

        fields = ["id", "user", "username", "balance", "updated_at"]

        read_only_fields = fields


# Admin wallet summary
class AdminWalletSummaryView(APIView):

    permission_classes = [IsSuperAdmin]

    def get(self, request):

        require_demo()

        wallet = Wallet.objects.filter(
            key="platform"
        ).first()

        transactions = WalletTransaction.objects.filter(
            wallet__key="platform"
        )

        totals = transactions.aggregate(

            credits=Sum(
                "amount",
                filter=Q(amount__gt=0),
                default=0
            ),

            debits=Sum(
                "amount",
                filter=Q(amount__lt=0),
                default=0
            ),

            booking_credits=Sum(
                "amount",
                filter=Q(kind="booking_credit"),
                default=0
            ),

            refunds=Sum(
                "amount",
                filter=Q(kind="refund_debit"),
                default=0
            ),

            transaction_count=Count("id"),

            booking_payment_count=Count(
                "id",
                filter=Q(kind="booking_credit")
            ),

            refund_count=Count(
                "id",
                filter=Q(kind="refund_debit")
            ),
        )

        customer_totals = Wallet.objects.filter(
            user__isnull=False,
            user__is_superuser=False
        ).aggregate(

            total_balance=Sum("balance", default=0),

            wallet_count=Count("id")
        )

        return Response(
            {
                "balance": f"{wallet.balance:.2f}" if wallet else "0.00",

                "credits": f"{totals['credits']:.2f}",

                "debits": f"{abs(totals['debits']):.2f}",

                "booking_credits": f"{totals['booking_credits']:.2f}",

                "refunds": f"{abs(totals['refunds']):.2f}",

                "transaction_count": totals["transaction_count"],

                "booking_payment_count": totals["booking_payment_count"],

                "refund_count": totals["refund_count"],

                "customer_wallet_count": customer_totals["wallet_count"],

                "customer_wallet_balance": f"{customer_totals['total_balance']:.2f}",

                "currency": "INR",

                "demo_enabled": True,
            },
            status=status.HTTP_200_OK,
        )


# Admin customer wallet list
class AdminCustomerWalletListView(generics.ListAPIView):

    permission_classes = [IsSuperAdmin]

    serializer_class = AdminWalletSerializer

    pagination_class = WalletPagination

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]

    search_fields = ["user__username", "user__email"]

    ordering_fields = ["id", "balance", "updated_at"]

    ordering = ["-id"]

    def get_queryset(self):

        require_demo()

        return Wallet.objects.filter(
            user__isnull=False,
            user__is_superuser=False
        ).select_related("user")

# Admin wallet transaction history
class AdminTransactionListView(generics.ListAPIView):

    permission_classes = [IsSuperAdmin]

    serializer_class = AdminWalletTransactionSerializer

    pagination_class = WalletPagination

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "reference",
        "kind",
        "booking__reference",
        "booking__user__username",
        "booking__user__email",
        "booking__user__first_name",
        "booking__user__last_name",
    ]

    ordering_fields = [
        "amount",
        "created_at",
    ]

    ordering = ["-created_at", "-id"]

    def get_queryset(self):

        require_demo()

        refunds = WalletTransaction.objects.filter(
            wallet__key="platform",
            booking_id=OuterRef("booking_id"),
            kind=WalletTransaction.Kind.REFUND_DEBIT,
        )

        return WalletTransaction.objects.filter(
            wallet__key="platform"
        ).select_related(
            "booking",
            "booking__user",
            "booking__payment",
            "booking__gateway_order",
            "booking__payment__razorpay_refund",
        ).annotate(
            wallet_refund_recorded=Exists(refunds)
        )

# Admin booking refund
class AdminRefundView(APIView):

    permission_classes = [IsSuperAdmin]

    def post(self, request, pk):

        booking = refund_booking(pk)

        return Response(
            {
                "message": "Booking refunded successfully.",
                "booking_id": booking.pk,
                "status": booking.status,
            },
            status=status.HTTP_200_OK,
        )


# Customer wallet recharge
class WalletRechargeView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = WalletRechargeSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        transaction = recharge(
            user=request.user,
            amount=serializer.validated_data["amount"],
            request_id=serializer.validated_data["request_id"],
        )

        return Response(
            {
                "message": "Wallet recharged successfully.",
                "transaction": WalletTransactionSerializer(transaction).data,
                "balance": str(get_balance(request.user)),
                "currency": "INR",
            },
            status=status.HTTP_200_OK,
        )


class CustomerTransactionListView(generics.ListAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = WalletTransactionSerializer

    pagination_class = WalletPagination

    def get_queryset(self):

        return transaction_history(self.request.user)


class WalletPaymentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        booking = pay_booking(user=request.user, booking_id=pk)

        return Response(
            {
                "message": "Wallet payment successful.",
                "booking_id": booking.pk,
                "booking_reference": booking.reference,
                "booking_status": booking.status,
                "amount_paid": str(booking.total_price),
                "wallet_balance": str(get_balance(request.user)),
                "currency": "INR",
            },
            status=status.HTTP_200_OK,
        )
