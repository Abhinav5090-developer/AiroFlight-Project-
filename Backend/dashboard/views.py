from rest_framework.decorators import api_view, permission_classes
from .permissions import IsSuperAdmin
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


# Admin dashboard.

@api_view(['GET'])
@permission_classes([IsSuperAdmin])
def dashboard(request):
    customers = User.objects.filter(is_superuser=False, is_staff=False)
    week_ago = timezone.now() - timedelta(days=7)

    return Response({
        "message": "Welcome to Airo Admin Dashboard",
        "total_customers": customers.count(),
        "active_customers": customers.filter(is_active=True).count(),
        "inactive_customers": customers.filter(is_active=False).count(),
        "joined_this_week": customers.filter(date_joined__gte=week_ago).count(),
    })
