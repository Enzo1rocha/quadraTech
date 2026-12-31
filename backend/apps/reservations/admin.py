from django.contrib import admin

from .models import CalendarSubscriptionToken, Reservation, ReservationMaterial


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = [
        'reservation_date', 'start_time', 'venue', 'user',
        'status', 'is_extra', 'is_recurring',
    ]
    list_filter = ['status', 'is_extra', 'is_recurring']
    search_fields = ['title', 'venue__name', 'user__email']
    date_hierarchy = 'reservation_date'
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(ReservationMaterial)
class ReservationMaterialAdmin(admin.ModelAdmin):
    list_display = ['reservation', 'material', 'quantity', 'return_status']
    list_filter = ['return_status']
    readonly_fields = ['id', 'returned_at']


@admin.register(CalendarSubscriptionToken)
class CalendarSubscriptionTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'is_active', 'revoked_at', 'last_accessed_at']
    list_filter = ['is_active']
    search_fields = ['user__email']
    readonly_fields = ['id', 'token', 'created_at', 'revoked_at', 'last_accessed_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
