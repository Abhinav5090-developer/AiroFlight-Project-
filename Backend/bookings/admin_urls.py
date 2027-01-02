from django.urls import path
from . import views as v

urlpatterns = [
    path('bookings/', v.AdminBookingListView.as_view(), name='admin-booking-list'),
    path('bookings/<int:pk>/', v.AdminBookingDetailView.as_view(), name='admin-booking-detail'),
]
