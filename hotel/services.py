from django.core.cache import cache
from django.db.models import Count

from .models import RoomCategory

# Ключ кэша — должен быть в одном месте, чтобы и читать, и сбрасывать
CATEGORIES_WITH_COUNTS_KEY = "categories_with_booking_counts"


def get_categories_with_counts():
    """
    Возвращает список категорий с количеством бронирований в каждой.
    Результат кэшируется на 5 минут.
    """
    return cache.get_or_set(
        CATEGORIES_WITH_COUNTS_KEY,
        lambda: list(
            RoomCategory.objects.annotate(
                bookings_count=Count("bookings")
            ).order_by("name")
        ),
        timeout=300,
    )


def invalidate_categories_cache():
    """Сброс кэша категорий при изменении бронирования."""
    cache.delete(CATEGORIES_WITH_COUNTS_KEY)