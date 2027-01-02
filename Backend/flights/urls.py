from django.urls import path


from .views import (
    CustomerFlightSearchView,
    CustomerFlightDetailView,
    CustomerSavedFlightListCreateView,
    CustomerSavedFlightDeleteView,
    CustomerFlightCartListCreateView,
    CustomerFlightCartDetailView,
    CustomerAirportListView,
    CustomerAirlineListView,
)


urlpatterns = [
    path('search/',CustomerFlightSearchView.as_view(),name='flight-search'),
    path('flights/<int:pk>/',CustomerFlightDetailView.as_view(),name='customer-flight-detail'),
    path('saved-flights/',CustomerSavedFlightListCreateView.as_view(),name='saved-flight-list-create'),
    path('saved-flights/<int:pk>/',CustomerSavedFlightDeleteView.as_view(),name='saved-flight-delete' ),
    path('cart/',CustomerFlightCartListCreateView.as_view(),name = 'customer-flight-cart'),
    path('cart/<int:pk>/',CustomerFlightCartDetailView.as_view(),name = 'customer-cart-detail'),
    path('search/', CustomerFlightSearchView.as_view(), name='flight-search'),
    path('flights/<int:pk>/', CustomerFlightDetailView.as_view(), name='customer-flight-detail'),
    path('saved-flights/', CustomerSavedFlightListCreateView.as_view(), name='saved-flight-list-create'),
    path('saved-flights/<int:pk>/', CustomerSavedFlightDeleteView.as_view(), name='saved-flight-delete'),
    path('cart/', CustomerFlightCartListCreateView.as_view(), name='customer-flight-cart'),
    path('cart/<int:pk>/', CustomerFlightCartDetailView.as_view(), name='customer-cart-detail'),
    path('airports/',CustomerAirportListView.as_view(),name='customer-airport-list'),
    path('airlines/',CustomerAirlineListView.as_view(),name='customer-airline-list'),

]