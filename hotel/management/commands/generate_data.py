import random
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from hotel.models import Booking, RoomCategory, Service


FIRST_NAMES = [
    "Иван", "Пётр", "Алексей", "Дмитрий", "Сергей", "Андрей", "Михаил",
    "Николай", "Владимир", "Александр", "Елена", "Мария", "Анна", "Ольга",
    "Татьяна", "Наталья", "Юлия", "Екатерина", "Светлана", "Ирина",
]

LAST_NAMES = [
    "Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов", "Васильев",
    "Соколов", "Михайлов", "Новиков", "Фёдоров", "Морозов", "Волков", "Алексеев",
    "Лебедев", "Семёнов", "Егоров", "Павлов", "Козлов", "Степанов",
]


class Command(BaseCommand):
    help = "Генерирует тестовые бронирования"

    def add_arguments(self, parser):
        parser.add_argument("--bookings", type=int, default=100_000)

    def handle(self, *args, **options):
        count = options["bookings"]

        categories = list(RoomCategory.objects.all())
        services = list(Service.objects.all())

        if not categories:
            self.stderr.write(self.style.ERROR("Нет категорий. Создай в админке."))
            return

        self.stdout.write(f"Категорий: {len(categories)} | Услуг: {len(services)}")

        valid_statuses = [code for code, _ in Booking.STATUS_CHOICES]
        users = self._prepare_users()
        self.stdout.write(f"Пользователей: {len(users)}")

        self.stdout.write(f"Генерируем {count:,} бронирований...")
        self._generate_bookings(count, categories, users, valid_statuses)

        if services:
            self.stdout.write("Привязываем услуги...")
            self._attach_services(services)

        self.stdout.write(self.style.SUCCESS("Готово!"))

    def _prepare_users(self):
        users = []
        admin = User.objects.filter(is_superuser=True).first()
        if admin:
            users.append(admin)
        for i in range(1, 21):
            u, _ = User.objects.get_or_create(username=f"user_{i}")
            users.append(u)
        return users

    def _generate_bookings(self, count, categories, users, statuses):
        today = date.today()
        batch = 5000
        done = 0

        while done < count:
            size = min(batch, count - done)
            objs = []
            for _ in range(size):
                check_in = today - timedelta(days=random.randint(0, 365))
                check_out = check_in + timedelta(days=random.randint(1, 14))
                name = f"{random.choice(LAST_NAMES)} {random.choice(FIRST_NAMES)}"

                comment = ""
                if random.random() < 0.3:
                    comment = f"Комментарий #{random.randint(1, 9999)}"

                objs.append(Booking(
                    user=random.choice(users),
                    room_category=random.choice(categories),
                    guest_name=name,
                    check_in=check_in,
                    check_out=check_out,
                    status=random.choice(statuses),
                    comment=comment,
                ))

            Booking.objects.bulk_create(objs)
            done += size
            self.stdout.write(f"   {done:,} / {count:,} ({done / count * 100:.1f}%)")

    def _attach_services(self, services):
        through = Booking.services.through
        ids = list(Booking.objects.values_list("pk", flat=True))
        batch = 2000
        max_services = len(services)

        for i in range(0, len(ids), batch):
            rels = []
            for bid in ids[i:i + batch]:
                if random.random() < 0.3:
                    k = random.randint(1, min(3, max_services))
                    chosen = random.sample(services, k=k)
                    for srv in chosen:
                        rels.append(through(booking_id=bid, service_id=srv.pk))
            if rels:
                through.objects.bulk_create(rels, ignore_conflicts=True)
            self.stdout.write(f"   услуги: {min(i + batch, len(ids)):,} / {len(ids):,}")