from django.core.cache import cache
from django.db.models import Count

from .models import RoomCategory

CATEGORIES_WITH_COUNTS_KEY = "categories_with_booking_counts"


def get_categories_with_counts():
    return cache.get_or_set(
        CATEGORIES_WITH_COUNTS_KEY,
        lambda: list(
            RoomCategory.objects.annotate(bookings_count=Count("bookings")).order_by("name")
        ),
        timeout=300,
    )


def invalidate_categories_cache():
    cache.delete(CATEGORIES_WITH_COUNTS_KEY)