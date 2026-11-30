from rest_framework.decorators import api_view, permission_classes
from .permissions import IsSuperAdmin
from rest_framework.response import Response


# Admin dashboard.

@api_view(['GET'])
@permission_classes([IsSuperAdmin])
def dashboard(request):
    return Response({
        "message": "Welcome to Airo Admin Dashboard"
    })
