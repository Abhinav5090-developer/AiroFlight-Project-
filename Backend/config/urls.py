
from django.contrib import admin
from django.urls import path
from Airo_booking.views import home 

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/home/',home),
    path('',home)
    
]
