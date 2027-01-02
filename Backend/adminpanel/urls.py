from django.urls import path
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenRefreshView
from .views import AdminLoginView, AdminUserListView
from .views import AdminUserDetailView
from .views import AdminUserStatusView
from flights import views as v 


from flights.views import (
AdminAirportListCreateView,
AdminAirportDetailView,
AdminAirportStatusView,
AdminAirportDeleteView,
AdminAirportRestoreView,
AdminDeletedAirportListView,
AdminAirlineListCreateView,
AdminAirlineDetailView,
AdminAirlineStatusView,
AdminAirlineDeleteView,
AdminAirlineRestoreView,
AdminDeletedAirlineListView,
AdminAircraftListCreateView,
AdminAircraftDetailView,
AdminAircraftDeleteView,
AdminAircraftRestoreView,
AdminFlightListCreateView,
AdminFlightDetailView,
AdminFlightStatusView,
AdminFlightDeleteView,
AdminFlightRestoreView,
AdminDeletedFlightListView,
AdminFlightFareListCreateView,
AdminFlightFareDetailView,
AdminFlightFareStatusView,



)

from bookings.views import AdminRazorpayRefundView,AdminRazorpayRefundStatusView


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token_refresh'


urlpatterns = [
    path('login/', AdminLoginView.as_view()),
    path('token/refresh/', ThrottledTokenRefreshView.as_view()),
    path('users/', AdminUserListView.as_view()),
    path('users/<int:pk>/', AdminUserDetailView.as_view(),name='admin-user-detail'),
    path('users/<int:pk>/status/', AdminUserStatusView.as_view()),
    path('airports/',AdminAirportListCreateView.as_view(), name = 'airport_list-create'),
    path('airports/<int:pk>/', AdminAirportDetailView.as_view(), name = 'airport-details'),
    path('airports/<int:pk>/status/',AdminAirportStatusView.as_view(),name = 'airport-status'),
    path('airports/<int:pk>/delete/',AdminAirportDeleteView.as_view(),name= 'airport-delete'),
    path('airports/<int:pk>/restore/',AdminAirportRestoreView.as_view(),name='airport-restore'),
    path('airports/deleted/',AdminDeletedAirportListView.as_view(),name='airport-deleted-list'),
    path('airlines/',AdminAirlineListCreateView.as_view(),name = 'airline-list-create'),
    path('airlines/<int:pk>/',AdminAirlineDetailView.as_view(),name = 'airline-details'),
    path('airlines/<int:pk>/status/',AdminAirlineStatusView.as_view(),name = 'airline-status'),
    path('airlines/<int:pk>/delete/',AdminAirlineDeleteView.as_view(),name = 'airline-delete'),
    path('airlines/<int:pk>/restore/',AdminAirlineRestoreView.as_view(),name = 'airline-restore'),
    path('airlines/deleted/',AdminDeletedAirlineListView.as_view(),name = 'airline-deleted-list'),
    path('aircrafts/',AdminAircraftListCreateView.as_view(),name = 'aircraft-list-create'),
    path('aircrafts/<int:pk>/',AdminAircraftDetailView.as_view(),name='aircraft-detail'),
    path('aircrafts/<int:pk>/delete/',AdminAircraftDeleteView.as_view(),name = 'aircraft-delete'),
    path('aircrafts/<int:pk>/restore/',AdminAircraftRestoreView.as_view(),name = 'aircraft-restore'),
    path('aircrafts/<int:pk>/images/', v.AdminAircraftImageListCreateView.as_view(),name = 'aircraft-images'),
    path('aircrafts/<int:pk>/images/<int:image_id>/',v.AdminAircraftImageDeleteView.as_view(),name='aircraft-image-delete'),
    path('flights/<int:pk>/',AdminFlightDetailView.as_view(),name='flight-detail'),
    path('flights/',AdminFlightListCreateView.as_view(),name='admin-flight-list-create'),
    path('flights/<int:pk>/status/',AdminFlightStatusView.as_view(),name='admin-flight-status'),
    path('flights/<int:pk>/delete/',AdminFlightDeleteView.as_view(),name='admin-flight-delete'),
    path('flights/<int:pk>/restore/',AdminFlightRestoreView.as_view(),name = 'admin-flight-restore'),
    path('flights/delete/',AdminDeletedFlightListView.as_view(),name = 'admin-delete-flight-list'),
    path('flights/<int:pk>/fares/',AdminFlightFareListCreateView.as_view(),name='admin-flight-fares' ),
    path('flights/<int:pk>/fares/<int:fare_id>/',AdminFlightFareDetailView.as_view(),name='admin-flight-fare-detail'),
    path('flights/<int:pk>/fares/<int:fare_id>/status/',AdminFlightFareStatusView.as_view(),name = 'admin-flight-fare-status'),
    path('aircrafts/<int:pk>/status/',v.AdminAircraftStatusView.as_view(),name='aircraft-status'),
    path('aircrafts/deleted/',v.AdminDeletedAircraftListView.as_view(),name='aircraft-deleted-list'),
    
    path("bookings/<int:pk>/razorpay/refund/",AdminRazorpayRefundView.as_view(),name = "admin - razorpay-refund"),
    path("bookings/<int:pk>/razorpay/refund/reconcile/",AdminRazorpayRefundStatusView.as_view(),name="admin-razorpay-refund-status"),
]


