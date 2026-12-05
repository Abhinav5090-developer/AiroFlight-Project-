from rest_framework import generics

from .models import Airport
from .serializers import AirportSerializer
from .pagination import AirportPagination
from adminpanel.permissions import IsSuperAdmin



class AdminAirportListCreateView(generics.ListCreateAPIView):

    queryset = Airport.objects.filter(
        is_deleted=False
    ).order_by('-created_at', '-id')

    serializer_class = AirportSerializer

    permission_classes = [IsSuperAdmin]

    pagination_class = AirportPagination