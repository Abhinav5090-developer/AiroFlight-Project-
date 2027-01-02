from django.urls import path

from .views import (
    AdminWalletSummaryView,
    AdminCustomerWalletListView,
    AdminTransactionListView,
    AdminRefundView,
)

urlpatterns = [
    path(
        "wallet/",
        AdminWalletSummaryView.as_view(),
        name="admin-wallet-summary",
    ),
    path(
        "wallet/customers/",
        AdminCustomerWalletListView.as_view(),
        name="admin-customer-wallets",
    ),
    path(
        "wallet/transactions/",
        AdminTransactionListView.as_view(),
        name="admin-wallet-transactions",
    ),
    path(
        "bookings/<int:pk>/wallet-refund/",
        AdminRefundView.as_view(),
        name="admin-wallet-refund",
    ),
]