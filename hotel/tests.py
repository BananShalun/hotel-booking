from datetime import date

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from .models import Booking, RoomCategory, Service


class BookingModelTest(TestCase):
    """Специальные критерии темы: ночи, стоимость, пересечение дат."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username="modeluser", password="Pass12345!")
        self.category = RoomCategory.objects.create(name="Стандарт", base_price=2500, capacity=2)
        self.service = Service.objects.create(name="Завтрак", price=500)

    def test_get_nights(self):
        booking = Booking.objects.create(
            user=self.user, room_category=self.category, guest_name="Иванов",
            check_in=date(2026, 11, 1), check_out=date(2026, 11, 5),
        )
        self.assertEqual(booking.get_nights(), 4)

    def test_calculate_total_cost(self):
        booking = Booking.objects.create(
            user=self.user, room_category=self.category, guest_name="Иванов",
            check_in=date(2026, 11, 1), check_out=date(2026, 11, 4),
        )
        booking.services.add(self.service)
        self.assertEqual(booking.calculate_total_cost(), 8000)

    def test_overlapping_dates(self):
        Booking.objects.create(
            user=self.user, room_category=self.category, guest_name="Петров",
            check_in=date(2026, 11, 1), check_out=date(2026, 11, 5),
        )
        self.assertEqual(
            Booking.objects.overlapping(date(2026, 11, 3), date(2026, 11, 7)).count(), 1
        )
        self.assertEqual(
            Booking.objects.overlapping(date(2026, 11, 10), date(2026, 11, 15)).count(), 0
        )


class AccessAndAuthTest(TestCase):
    """ЛР3: регистрация, вход, сессия, роли, защита чужих данных."""

    def setUp(self):
        cache.clear()
        self.category = RoomCategory.objects.create(name="Люкс", base_price=10000, capacity=3)
        self.owner = User.objects.create_user(
            username="owner", password="Pass12345!", email="owner@mail.ru"
        )
        self.other = User.objects.create_user(
            username="other", password="Pass12345!", email="other@mail.ru"
        )
        self.admin = User.objects.create_user(
            username="boss", password="Pass12345!", is_staff=True
        )
        self.booking = Booking.objects.create(
            user=self.owner, room_category=self.category, guest_name="Владелец",
            check_in=date(2027, 1, 1), check_out=date(2027, 1, 5),
        )

    def test_register_creates_user_with_hashed_password(self):
        resp = self.client.post("/register/", {
            "full_name": "Тестов Тест Тестович",
            "username": "newuser",
            "email": "new@mail.ru",
            "password1": "StrongPass99!",
            "password2": "StrongPass99!",
        })
        self.assertEqual(resp.status_code, 302)
        user = User.objects.get(username="newuser")
        self.assertTrue(user.check_password("StrongPass99!"))
        self.assertNotEqual(user.password, "StrongPass99!")
        self.assertFalse(user.is_staff)

    def test_register_duplicate_email_rejected(self):
        resp = self.client.post("/register/", {
            "full_name": "Дубль",
            "username": "unique1",
            "email": "owner@mail.ru",
            "password1": "StrongPass99!",
            "password2": "StrongPass99!",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="unique1").exists())

    def test_register_duplicate_username_rejected(self):
        resp = self.client.post("/register/", {
            "full_name": "Дубль Логина",
            "username": "owner",
            "email": "fresh@mail.ru",
            "password1": "StrongPass99!",
            "password2": "StrongPass99!",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(email="fresh@mail.ru").count(), 0)

    def test_login_by_email_and_logout(self):
        resp = self.client.post("/login/", {
            "username": "owner@mail.ru",
            "password": "Pass12345!",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.client.get("/my/").status_code, 200)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/my/").status_code, 302)

    def test_login_by_username_also_works(self):
        resp = self.client.post("/login/", {
            "username": "owner",
            "password": "Pass12345!",
        })
        self.assertEqual(resp.status_code, 302)

    def test_login_with_wrong_password_fails(self):
        resp = self.client.post("/login/", {
            "username": "owner@mail.ru",
            "password": "WrongPass999!",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.client.get("/my/").status_code, 302)

    def test_my_bookings_shows_only_own(self):
        Booking.objects.create(
            user=self.other, room_category=self.category, guest_name="Чужой",
            check_in=date(2027, 2, 1), check_out=date(2027, 2, 3),
        )
        self.client.force_login(self.owner)
        resp = self.client.get("/my/")
        for booking in resp.context["bookings"]:
            self.assertEqual(booking.user, self.owner)

    def test_foreign_record_returns_404(self):
        self.client.force_login(self.other)
        urls = (
            f"/bookings/{self.booking.pk}/",
            f"/bookings/{self.booking.pk}/edit/",
            f"/bookings/{self.booking.pk}/delete/",
        )
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_admin_list_forbidden_for_user(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get("/bookings/").status_code, 403)

    def test_admin_list_redirects_anonymous(self):
        self.assertEqual(self.client.get("/bookings/").status_code, 302)

    def test_admin_can_open_list_and_change_status(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/bookings/").status_code, 200)
        self.client.post(f"/bookings/{self.booking.pk}/status/", {"status": "confirmed"})
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, "confirmed")

    def test_user_cannot_change_status(self):
        self.client.force_login(self.owner)
        resp = self.client.post(
            f"/bookings/{self.booking.pk}/status/", {"status": "confirmed"}
        )
        self.assertEqual(resp.status_code, 403)


class QueryCountTest(TestCase):
    """Тест числа SQL-запросов — защита оптимизации от регрессии."""

    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(
            username="qadmin", password="Pass12345!", is_staff=True
        )
        self.category = RoomCategory.objects.create(name="Стандарт", base_price=2500, capacity=2)
        for i in range(30):
            Booking.objects.create(
                user=self.admin, room_category=self.category, guest_name=f"Гость {i}",
                check_in=date(2026, 11, 1), check_out=date(2026, 11, 5),
            )

    def test_query_count_does_not_grow(self):
        self.client.force_login(self.admin)
        with self.assertNumQueries(7):
            self.client.get("/bookings/")