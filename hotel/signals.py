from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import Booking
from .services import invalidate_categories_cache


@receiver([post_save, post_delete], sender=Booking)
def reset_categories_cache(sender, **kwargs):
    """Сбрасываем кэш категорий при создании/изменении/удалении брони."""
    invalidate_categories_cache()