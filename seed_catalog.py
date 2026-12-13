import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hotel_project.settings")
django.setup()

from hotel.models import RoomCategory, Service

CATEGORIES = [
    ("Эконом", 1500, 1),
    ("Стандарт", 2500, 2),
    ("Комфорт", 3500, 2),
    ("Семейный", 4500, 4),
    ("Бизнес", 6000, 2),
    ("Студия", 5000, 3),
    ("Делюкс", 8000, 3),
    ("Люкс", 10000, 4),
]

SERVICES = [
    ("Завтрак", 500), ("Трансфер", 1200), ("SPA", 2500), ("Парковка", 300),
    ("Поздний выезд", 800), ("Ужин", 900), ("Прачечная", 400),
    ("Детская кроватка", 250), ("Мини-бар", 1500), ("Экскурсия", 2000),
]

for name, price, cap in CATEGORIES:
    obj, created = RoomCategory.objects.get_or_create(
        name=name, defaults={"base_price": price, "capacity": cap})
    print(("+ " if created else "= ") + name)

for name, price in SERVICES:
    obj, created = Service.objects.get_or_create(name=name, defaults={"price": price})
    print(("+ " if created else "= ") + name)

print(f"Категорий: {RoomCategory.objects.count()} | Услуг: {Service.objects.count()}")