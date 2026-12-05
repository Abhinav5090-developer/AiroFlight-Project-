from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.generics import ListAPIView
from django.contrib.auth import get_user_model
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.generics import RetrieveDestroyAPIView
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .serializers import AdminLoginSerializer, UserSerializer
from dashboard.pagination import UserPagination
from dashboard.permissions import IsSuperAdmin

User = get_user_model()


class AdminLoginView(TokenObtainPairView):
    serializer_class = AdminLoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'admin_login'


class AdminUserListView(ListAPIView):
    queryset = User.objects.filter(is_superuser=False, is_staff=False)
    serializer_class = UserSerializer
    permission_classes = [IsSuperAdmin]
    pagination_class = UserPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['id', 'username', 'date_joined']
    ordering = ['-id']

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get('status')

        if status_filter == 'active':
            return queryset.filter(is_active=True)
        if status_filter == 'inactive':
            return queryset.filter(is_active=False)

        return queryset

class AdminUserDetailView(RetrieveDestroyAPIView):

    queryset = User.objects.filter(is_superuser=False, is_staff=False)
    serializer_class = UserSerializer
    permission_classes = [IsSuperAdmin]
    
class AdminUserStatusView(APIView):

    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):

        user = get_object_or_404(
            User,
            pk=pk,
            is_superuser=False,
            is_staff=False
        )

        is_active = request.data.get('is_active')

        if not isinstance(is_active, bool):
            return Response({
                "error": "is_active must be true or false"
            }, status=400)

        user.is_active = is_active
        user.save(update_fields=['is_active'])

        return Response({
            "message": "User status updated successfully",
            "username": user.username,
            "is_active": user.is_active
        })
