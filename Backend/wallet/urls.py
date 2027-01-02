from django.urls import path

from .views import (
    CustomerWalletView,
    WalletRechargeView,
    CustomerTransactionListView,
    WalletPaymentView,
)

urlpatterns = [
    path(
        "wallet/",
        CustomerWalletView.as_view(),
        name="customer-wallet",
    ),
    path(
        "wallet/recharge/",
        WalletRechargeView.as_view(),
        name="wallet-recharge",
    ),
    path(
    "wallet/transactions/",
    CustomerTransactionListView.as_view(),
    name="wallet-transactions",
    ),
    path(
    "bookings/<int:pk>/wallet-payment/",
    WalletPaymentView.as_view(),
    name="booking-wallet-payment",
),
]