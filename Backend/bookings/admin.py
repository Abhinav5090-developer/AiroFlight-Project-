from django.contrib import admin
from .models import Booking, BookingPassenger, Payment

class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(Booking)
class BookingAdmin(ReadOnlyAdmin):
    list_display = ['reference', 'user', 'status', 'quantity', 'total_price', 'created_at']
    list_filter = ['status']
    search_fields = ['reference', 'user__username']

@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ['reference', 'booking', 'amount', 'provider', 'created_at']
