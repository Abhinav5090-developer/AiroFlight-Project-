from decimal import Decimal
from rest_framework import serializers

from .models import Wallet, WalletTransaction 

class WalletSerializer(serializers.ModelSerializer):

    class Meta:

        model = Wallet

        fields = [
            'id',
            'balance',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields


class WalletRechargeSerializer(serializers.Serializer):

    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('1.00'),
        max_value=Decimal('50000.00')
    )

    request_id = serializers.UUIDField()

    def create(self, validated_data):

        raise NotImplementedError(
            "Wallet recharge is handled by services.py."
        )

    def update(self, instance, validated_data):

        raise NotImplementedError(
            "Recharge updates are not supported."
        )


class WalletTransactionSerializer(serializers.ModelSerializer):

    kind_display = serializers.CharField(
        source='get_kind_display',
        read_only=True
    )

    class Meta:

        model = WalletTransaction

        fields = [
            'id',
            'booking',
            'kind',
            'kind_display',
            'amount',
            'balance_after',
            'reference',
            'created_at',
        ]

        read_only_fields = fields
        
class AdminWalletTransactionSerializer(WalletTransactionSerializer):
    payment_details = serializers.SerializerMethodField()

    gateway_order = serializers.SerializerMethodField()

    gateway_refund = serializers.SerializerMethodField()

    wallet_refund_recorded = serializers.BooleanField(
    read_only=True
    )

    customer_id = serializers.IntegerField(
        source="booking.user_id",
        read_only=True,
        default=None
    )

    customer_username = serializers.CharField(
        source="booking.user.username",
        read_only=True,
        default=None
    )

    customer_name = serializers.SerializerMethodField()

    customer_email = serializers.EmailField(
        source="booking.user.email",
        read_only=True,
        default=None
    )

    booking_reference = serializers.CharField(
        source="booking.reference",
        read_only=True,
        default=None
    )

    booking_status = serializers.CharField(
        source="booking.status",
        read_only=True,
        default=None
    )

    flight_snapshot = serializers.JSONField(
        source="booking.flight_snapshot",
        read_only=True,
        default=None
    )

    class Meta(WalletTransactionSerializer.Meta):

        fields = WalletTransactionSerializer.Meta.fields + [

        "customer_id",
        "customer_username",
        "customer_name",
        "customer_email",
        "booking_reference",
        "booking_status",
        "flight_snapshot",
        "payment_details",
        "gateway_order",
        "gateway_refund",
        "wallet_refund_recorded",

    ]

        read_only_fields = fields

    def get_customer_name(self, obj):

        if not obj.booking:
            return None

        user = obj.booking.user

        return user.get_full_name() or user.username
    
    def get_payment_details(self, obj):

        if not obj.booking:
            return None

        payment = getattr(
                obj.booking,
                "payment",
            None
        )

        if not payment:
            return None

        return {
        "id": payment.pk,
        "provider": payment.provider,
        "amount": str(payment.amount),
        "currency": payment.currency,
        "reference": payment.reference,
        "created_at": payment.created_at.isoformat(),
        }
        
    def get_gateway_order(self, obj):

        if not obj.booking:
            return None

        order = getattr(
                obj.booking,
                "gateway_order",
                None
            )

        if not order:
            return None

        return {
            "order_id": order.order_id,
            "payment_id": order.payment_id,
            "amount_paise": order.amount_paise,
            "state": order.state,
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat(),
    }
    def get_gateway_refund(self, obj):

        if not obj.booking:
            return None

        payment = getattr(
                obj.booking,
                "payment",
                None
        )

        if not payment:
            return None

        refund = getattr(
                payment,
                "razorpay_refund",
                None
        )

        if not refund:
            return None

        return {
                "refund_id": refund.refund_id,
                "reference": str(refund.reference),
                "amount_paise": refund.amount_paise,
                "state": refund.state,
                "created_at": refund.created_at.isoformat(),
                "updated_at": refund.updated_at.isoformat(),
        }