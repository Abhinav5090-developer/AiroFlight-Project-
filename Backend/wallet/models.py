from decimal import Decimal

from django.conf import settings
from django.db import models


class Wallet(models.Model):

    objects = models.Manager()

    key = models.CharField(
        max_length=100,
        unique=True
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='wallet',
        null=True,
        blank=True
    )

    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00')
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        constraints = [
            models.CheckConstraint(
                condition=models.Q(balance__gte=0),
                name='wallet_non_negative_balance'
            )
        ]

    def __str__(self):

        return f'{self.key} - {self.balance}'


class WalletTransaction(models.Model):

    objects = models.Manager()

    class Kind(models.TextChoices):

        RECHARGE = 'recharge', 'Recharge'

        BOOKING_DEBIT = 'booking_debit', 'Booking debit'

        BOOKING_CREDIT = 'booking_credit', 'Booking credit'

        REFUND_CREDIT = 'refund_credit', 'Refund credit'

        REFUND_DEBIT = 'refund_debit', 'Refund debit'

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name='transactions'
    )

    booking = models.ForeignKey(
        'bookings.Booking',
        on_delete=models.PROTECT,
        related_name='wallet_transactions',
        null=True,
        blank=True
    )

    kind = models.CharField(
        max_length=20,
        choices=Kind.choices
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    balance_after = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    reference = models.CharField(
        max_length=100
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ['-created_at', '-id']

        constraints = [
            models.UniqueConstraint(
                fields=['wallet', 'kind', 'reference'],
                name='unique_wallet_transaction'
            ),

            models.CheckConstraint(
                condition=models.Q(balance_after__gte=0),
                name='transaction_non_negative_balance'
            )
        ]

    def __str__(self):

        return f'{self.kind} - {self.amount}'