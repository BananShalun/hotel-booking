from django.contrib import admin
from .models import Booking, RoomCategory, Service


@admin.register(RoomCategory)
class RoomCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "base_price", "capacity")
    list_filter = ("capacity",)
    search_fields = ("name",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price")
    search_fields = ("name",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "guest_name", "room_category", "user", "status",
                    "check_in", "check_out", "created_at")
    list_filter = ("status", "room_category", "services")
    search_fields = ("guest_name", "comment")
    list_select_related = ("room_category", "user")
    filter_horizontal = ("services",)
    date_hierarchy = "check_in"
    readonly_fields = ("created_at", "updated_at")
    list_per_page = 50
    actions = ("confirm_bookings", "cancel_bookings")

    @admin.action(description="Подтвердить выбранные бронирования")
    def confirm_bookings(self, request, queryset):
        for booking in queryset:
            booking.status = "confirmed"
            booking.save(update_fields=["status", "updated_at"])
        self.message_user(request, f"Подтверждено: {queryset.count()}")

    @admin.action(description="Отменить выбранные бронирования")
    def cancel_bookings(self, request, queryset):
        for booking in queryset:
            booking.status = "cancelled"
            booking.save(update_fields=["status", "updated_at"])
        self.message_user(request, f"Отменено: {queryset.count()}")