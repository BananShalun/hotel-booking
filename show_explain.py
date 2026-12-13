from hotel.models import Booking

print("=== 1. Поиск по категории и статусу (использует индекс room_category, status) ===")
qs1 = Booking.objects.filter(room_category_id=1, status='confirmed')
print("SQL:", qs1.query)
print("PLAN:")
print(qs1.explain())
print("\n")

print("=== 2. Поиск по датам (использует индекс check_in, check_out) ===")
qs2 = Booking.objects.filter(check_in__gte='2026-01-01', check_out__lte='2026-12-31')
print("SQL:", qs2.query)
print("PLAN:")
print(qs2.explain())
print("\n")

print("=== 3. Поиск по имени гостя (использует индекс guest_name) ===")
qs3 = Booking.objects.filter(guest_name__icontains='Иванов')
print("SQL:", qs3.query)
print("PLAN:")
print(qs3.explain())