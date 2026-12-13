from datetime import date

from django.test import TestCase
from django.contrib.auth.models import User

from .models import Booking, RoomCategory, Service
from django.core.cache import cache

from django.core.cache import cache

class BookingListViewTest(TestCase):
    def setUp(self):
        cache.clear()

class BookingModelTest(TestCase):
    """Тесты модели Booking (специальные критерии темы)."""

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.category = RoomCategory.objects.create(
            name="Стандарт", base_price=2500, capacity=2
        )
        self.service = Service.objects.create(name="Завтрак", price=500)

    def test_get_nights(self):
        """Проверка подсчёта ночей."""
        booking = Booking.objects.create(
            user=self.user,
            room_category=self.category,
            guest_name="Иванов Иван",
            check_in=date(2026, 11, 1),   # ← date, а не строка
            check_out=date(2026, 11, 5),  # ← date, а не строка
        )
        self.assertEqual(booking.get_nights(), 4)

    def test_calculate_total_cost(self):
        """
        Специальный критерий 2: расчёт стоимости проживания
        с учётом числа ночей и доп. услуг.
        """
        booking = Booking.objects.create(
            user=self.user,
            room_category=self.category,
            guest_name="Иванов Иван",
            check_in=date(2026, 11, 1),   # 3 ночи
            check_out=date(2026, 11, 4),
        )
        booking.services.add(self.service)

        # 2500 * 3 ночи + 500 услуга = 8000
        self.assertEqual(booking.calculate_total_cost(), 8000)

    def test_overlapping_dates(self):
        """
        Специальный критерий 1: проверка пересечения дат.
        """
        Booking.objects.create(
            user=self.user,
            room_category=self.category,
            guest_name="Петров",
            check_in=date(2026, 11, 1),
            check_out=date(2026, 11, 5),
        )
        # Пытаемся найти пересечения с 3 по 7 ноября
        overlapping = Booking.objects.overlapping(
            date(2026, 11, 3), date(2026, 11, 7)
        )
        self.assertEqual(overlapping.count(), 1)

        # А с 10 по 15 — пересечений быть не должно
        no_overlap = Booking.objects.overlapping(
            date(2026, 11, 10), date(2026, 11, 15)
        )
        self.assertEqual(no_overlap.count(), 0)


class BookingListViewTest(TestCase):
    """Тест главной страницы и числа SQL-запросов."""

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.category = RoomCategory.objects.create(
            name="Стандарт", base_price=2500, capacity=2
        )
        # Создаём 30 бронирований — чтобы убедиться, что число запросов
        # НЕ растёт с ростом числа записей
        for i in range(30):
            Booking.objects.create(
                user=self.user,
                room_category=self.category,
                guest_name=f"Гость {i}",
                check_in=date(2026, 11, 1),
                check_out=date(2026, 11, 5),
            )

    def test_list_view_returns_200(self):
        """Страница открывается без ошибок."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_query_count_does_not_grow(self):
        """
        Тест числа SQL-запросов (обязателен по заданию!).
        Должно быть ровно 5 запросов, независимо от числа бронирований.
        """
        with self.assertNumQueries(5):  # ← было 6, стало 5
            self.client.get("/")