from django.apps import AppConfig


class HotelConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "hotel"
    verbose_name = "Бронирование гостиницы"

    def ready(self):
        # Импортируем сигналы, чтобы они зарегистрировались при старте
        from . import signals  # noqa: F401