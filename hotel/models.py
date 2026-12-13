from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q


class RoomCategory(models.Model):
    name = models.CharField("Название категории", max_length=100, unique=True)
    base_price = models.DecimalField("Базовая цена за ночь", max_digits=10, decimal_places=2)
    capacity = models.PositiveIntegerField("Вместимость (чел.)", default=2)

    class Meta:
        verbose_name = "Категория номера"
        verbose_name_plural = "Категории номеров"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Service(models.Model):
    name = models.CharField("Название услуги", max_length=150, unique=True)
    price = models.DecimalField("Цена", max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = "Дополнительная услуга"
        verbose_name_plural = "Дополнительные услуги"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.price} ₽)"


class BookingQuerySet(models.QuerySet):
    def overlapping(self, check_in, check_out, exclude_pk=None):
        qs = self.filter(Q(check_in__lt=check_out) & Q(check_out__gt=check_in))
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)
        return qs


class BookingManager(models.Manager):
    def get_queryset(self):
        return BookingQuerySet(self.model, using=self._db)

    def overlapping(self, check_in, check_out, exclude_pk=None):
        return self.get_queryset().overlapping(check_in, check_out, exclude_pk)


class Booking(models.Model):
    objects = BookingManager()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Гость",
    )
    room_category = models.ForeignKey(
        RoomCategory,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="Категория номера",
    )
    services = models.ManyToManyField(
        Service,
        blank=True,
        related_name="bookings",
        verbose_name="Дополнительные услуги",
    )
    guest_name = models.CharField("Имя гостя", max_length=200, db_index=True)
    comment = models.TextField("Комментарий к брони", blank=True)

    STATUS_CHOICES = [
        ("pending", "Ожидает подтверждения"),
        ("confirmed", "Подтверждена"),
        ("cancelled", "Отменена"),
        ("completed", "Завершена"),
    ]
    status = models.CharField(
        "Статус", max_length=20, choices=STATUS_CHOICES,
        default="pending", db_index=True,
    )

    check_in = models.DateField("Дата заезда", db_index=True)
    check_out = models.DateField("Дата выезда", db_index=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["room_category", "status"]),
            models.Index(fields=["check_in", "check_out"]),
        ]

    def __str__(self):
        return f"Бронь #{self.pk} — {self.guest_name} ({self.check_in} → {self.check_out})"

    def get_nights(self):
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return 0

    def calculate_total_cost(self):
        nights = self.get_nights()
        if nights <= 0:
            return 0
        base = self.room_category.base_price * nights
        services_cost = sum(s.price for s in self.services.all())
        return base + services_cost

    def clean(self):
        super().clean()
        if self.check_in and self.check_out:
            if self.check_out <= self.check_in:
                raise ValidationError({
                    "check_out": "Дата выезда должна быть строго позже даты заезда."
                })
            overlap = Booking.objects.overlapping(
                self.check_in, self.check_out, exclude_pk=self.pk
            ).filter(room_category=self.room_category).exclude(status="cancelled")
            if overlap.exists():
                raise ValidationError(
                    f'Выбранные даты пересекаются с существующим бронированием '
                    f'категории "{self.room_category.name}".'
                )