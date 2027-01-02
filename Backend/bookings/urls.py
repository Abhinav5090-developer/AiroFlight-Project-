from django.urls import path
from . import views as v
from .views import CustomerSeatAvailabilityView


urlpatterns = [
    path('passengers/', v.PassengerListCreateView.as_view(), name='passenger-list-create'),
    path('passengers/<int:pk>/', v.PassengerDetailView.as_view(), name='passenger-detail'),
    path('bookings/', v.BookingListCreateView.as_view(), name='booking-list-create'),
    path('bookings/<int:pk>/', v.BookingDetailView.as_view(), name='booking-detail'),
    path('bookings/<int:pk>/cancel/', v.BookingCancelView.as_view(), name='booking-cancel'),
    path('bookings/<int:pk>/demo-payment/', v.DemoPaymentView.as_view(), name='booking-demo-payment'),
    path('bookings/<int:pk>/ticket/', v.TicketView.as_view(), name='booking-ticket'),
    path('cart/<int:pk>/seats/',CustomerSeatAvailabilityView.as_view(),name = 'customer-set-availability'),
    path("bookings/<int:pk>/razorpay/order/",v.RazorpayOrderCreateView.as_view(),name = "gateway-order"),
    path("bookings/<int:pk>/razorpay/verify/",v.RazorpayVerifyView.as_view(),name = "gateway-verify"),
    path("webhooks/razorpay/", v.RazorpayWebhookView.as_view(), name="razorpay-webhook"),
    path("bookings/<int:pk>/ticket/pdf/",v.TicketPDFView.as_view(),name="booking-ticket-pdf"),
    path("booking/<int:pk>/seats/",v.PendingBookingSeatView.as_view(),name="pending-booking-seats"),
    path("bookings/<int:pk>/razorpay/payment-link/",v.RazorpayPaymentLinkCreateView.as_view(),name="razorpay-payment-link"),
    path("bookings/<int:pk>/razorpay/payment-link/verify/",v.RazorpayPaymentLinkVerifyView.as_view(),name="razorpay-payment-link-verify"),
    path('bookings/<int:pk>/demo-qr/',v.DemoQRCreateView.as_view(),name='booking-demo-qr'),
]
