from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import AdminLoginView, AdminUserListView
from .views import AdminUserDetailView
from .views import AdminUserStatusView


urlpatterns = [
    path('login/', AdminLoginView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('users/', AdminUserListView.as_view()),
    path('users/<int:pk>/', AdminUserDetailView.as_view(),
    name='admin-user-detail'),
    path('users/<int:pk>/status/', AdminUserStatusView.as_view()),
    
]


