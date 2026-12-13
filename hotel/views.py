from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .forms import BookingForm, RegisterForm
from .models import Booking, RoomCategory, Service
from .services import get_categories_with_counts


# ---------- Декораторы ролей (ЛР3: проверка НА СЕРВЕРЕ) ----------

def admin_required(view_func):
    """ADMIN = is_staff. Аноним → на вход; USER → 403."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{settings.LOGIN_URL}?next={request.path}")
        if not request.user.is_staff:
            return render(request, "403.html", status=403)
        return view_func(request, *args, **kwargs)
    return wrapper


def _visible_bookings(user):
    """USER видит только свои записи, ADMIN — все (ЛР3, п.7)."""
    qs = Booking.objects.select_related("user", "room_category").prefetch_related("services")
    if user.is_staff:
        return qs
    return qs.filter(user=user)


# ---------- Публичные страницы (ЛР1) ----------

def home(request):
    context = {
        "categories_count": RoomCategory.objects.count(),
        "services_count": Service.objects.count(),
        "bookings_count": Booking.objects.count(),
    }
    return render(request, "hotel/home.html", context)


def catalog(request):
    """Каталог категорий-номеров: карточки, GET-фильтр по вместимости (ЛР2)."""
    categories = get_categories_with_counts()
    guests = request.GET.get("guests")
    if guests and guests.isdigit():
        categories = [c for c in categories if c.capacity >= int(guests)]
    return render(request, "hotel/catalog.html", {
        "categories": categories,
        "guests": guests or "",
    })


# ---------- Регистрация / вход (ЛР3) ----------

def register(request):
    if request.user.is_authenticated:
        return redirect("my_bookings")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Добро пожаловать, {user.first_name or user.username}! Регистрация успешна.")
            return redirect("my_bookings")
    else:
        form = RegisterForm()
    return render(request, "hotel/register.html", {"form": form})


# ---------- Личный кабинет USER (ЛР3, п.7) ----------

def my_bookings(request):
    if not request.user.is_authenticated:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    qs = (Booking.objects.filter(user=request.user)
          .select_related("room_category").prefetch_related("services"))
    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "hotel/my_bookings.html", {
        "page_obj": page_obj,
        "bookings": page_obj,
        "total": paginator.count,
        "status_choices": Booking.STATUS_CHOICES,
        "current_status": status or "",
    })


# ---------- Административный список всех броней (ЛР3, п.8) ----------
# Сохранена исходная оптимизированная логика: select_related, prefetch_related,
# count(), пагинация 50, кэш категорий.

@admin_required
def booking_list(request):
    queryset = Booking.objects.select_related("user", "room_category").prefetch_related("services")

    if request.GET.get("category"):
        queryset = queryset.filter(room_category_id=request.GET["category"])
    if request.GET.get("status"):
        queryset = queryset.filter(status=request.GET["status"])
    if request.GET.get("q"):
        queryset = queryset.filter(guest_name__icontains=request.GET["q"])

    total = queryset.count()
    paginator = Paginator(queryset, 50)
    page_obj = paginator.get_page(request.GET.get("page"))
    categories = get_categories_with_counts()

    return render(request, "hotel/booking_list.html", {
        "bookings": page_obj,
        "total": total,
        "categories": categories,
        "page_obj": page_obj,
        "status_choices": Booking.STATUS_CHOICES,
    })


# ---------- CRUD с проверкой владельца (ЛР2 + ЛР3) ----------

def booking_detail(request, pk):
    if not request.user.is_authenticated:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    booking = get_object_or_404(_visible_bookings(request.user), pk=pk)
    nights = booking.get_nights()
    base_cost = booking.room_category.base_price * nights
    services_cost = sum(s.price for s in booking.services.all())
    return render(request, "hotel/booking_detail.html", {
        "booking": booking,
        "nights": nights,
        "base_cost": base_cost,
        "services_cost": services_cost,
        "total_cost": base_cost + services_cost,
    })


def booking_create(request):
    if not request.user.is_authenticated:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    if request.method == "POST":
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user  # владелец — текущий пользователь (ЛР3)
            booking.save()
            form.save_m2m()
            messages.success(request, f"Бронирование #{booking.pk} успешно создано!")
            return redirect("booking_detail", pk=booking.pk)
    else:
        form = BookingForm(initial={
            "room_category": request.GET.get("category"),  # GET-параметр из каталога (ЛР2)
            "guest_name": request.user.get_full_name() or request.user.username,
        })
    return render(request, "hotel/booking_form.html", {"form": form, "title": "Новое бронирование"})


def booking_update(request, pk):
    if not request.user.is_authenticated:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    booking = get_object_or_404(_visible_bookings(request.user), pk=pk)
    if request.method == "POST":
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, f"Бронирование #{booking.pk} обновлено!")
            return redirect("booking_detail", pk=booking.pk)
    else:
        form = BookingForm(instance=booking)
    return render(request, "hotel/booking_form.html", {
        "form": form, "title": f"Редактирование #{booking.pk}", "booking": booking,
    })


def booking_delete(request, pk):
    if not request.user.is_authenticated:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    booking = get_object_or_404(_visible_bookings(request.user), pk=pk)
    if request.method == "POST":
        booking.delete()
        messages.success(request, "Бронирование удалено.")
        return redirect("my_bookings")
    return render(request, "hotel/booking_confirm_delete.html", {"booking": booking})


# ---------- Административное действие: смена статуса (ЛР3, п.8) ----------

@admin_required
@require_POST
def booking_status(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    new_status = request.POST.get("status")
    if new_status not in dict(Booking.STATUS_CHOICES):
        messages.error(request, "Недопустимый статус.")
        return redirect("booking_detail", pk=pk)
    booking.status = new_status
    booking.save(update_fields=["status", "updated_at"])  # save() → сигнал сбросит кэш
    messages.success(request, f"Статус брони #{booking.pk} изменён на «{booking.get_status_display()}».")
    return redirect("booking_detail", pk=pk)


# ---------- Кастомная 404 (ЛР1/ЛР2) ----------

def page_not_found(request, exception):
    return render(request, "404.html", status=404)