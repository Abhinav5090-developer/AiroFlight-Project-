# Public airport and airline selectors
The frontend uses existing numeric IDs until these endpoints are added. Do not expose the admin endpoint or put an admin token in the customer frontend.

## backend/flights/views.py
Append these two classes if not already present. Existing imports in your supplied views.py include generics, AllowAny, AirportSerializer, AirlineSerializer, Airport and Airline.

```python
class CustomerAirportListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AirportSerializer
    pagination_class = None
    queryset = Airport.objects.filter(
        is_active=True, is_deleted=False
    ).order_by('airport_code')


class CustomerAirlineListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AirlineSerializer
    pagination_class = None
    queryset = Airline.objects.filter(
        is_active=True, is_deleted=False
    ).order_by('airline_name')
```

## backend/flights/urls.py
Add imports:
```python
from .views import CustomerAirportListView, CustomerAirlineListView
```
Add paths inside existing urlpatterns:
```python
path('airports/', CustomerAirportListView.as_view(), name='customer-airports'),
path('airlines/', CustomerAirlineListView.as_view(), name='customer-airlines'),
```
Review serializers before publishing these endpoints: they should contain only public airport/airline information. For large catalogs, add server-side search and pagination later. No database changes or migrations needed for these views.
Run python manage.py check, then test GET /api/travel/airports/ and GET /api/travel/airlines/ without admin credentials. These are proposed endpoints, not known existing endpoints.
