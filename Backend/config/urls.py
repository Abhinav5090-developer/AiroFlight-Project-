from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/admin/', include('adminpanel.urls')),
    path('api/admin/', include('dashboard.urls')),
    path('api/accounts/', include('accounts.urls')),
    path('api/auth/', include('accounts.urls')),
    path('api/travel/', include('flights.urls')),
    path('api/travel/', include('bookings.urls')),
    path('api/admin/', include('bookings.admin_urls')),
    path("api/travel/", include("wallet.urls")),
    path("api/admin/", include("wallet.admin_urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
