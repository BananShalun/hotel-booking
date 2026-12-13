from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.contrib import messages
from .models import Booking, RoomCategory
from .forms import BookingForm
from .services import get_categories_with_counts

def booking_list(request):
    """Список бронирований с фильтрацией и пагинацией."""
    queryset = Booking.objects.select_related('user', 'room_category').prefetch_related('services')

    if request.GET.get("category"):
        queryset = queryset.filter(room_category_id=request.GET["category"])
    if request.GET.get("status"):
        queryset = queryset.filter(status=request.GET["status"])
    if request.GET.get("q"):
        queryset = queryset.filter(guest_name__icontains=request.GET["q"])

    total = queryset.count()
    paginator = Paginator(queryset, 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = get_categories_with_counts()

    return render(request, "hotel/booking_list.html", {
        "bookings": page_obj,
        "total": total,
        "categories": categories,
        "page_obj": page_obj,
    })


def booking_detail(request, pk):
    """Детальная страница бронирования с расчётом стоимости."""
    booking = get_object_or_404(
        Booking.objects.select_related('user', 'room_category').prefetch_related('services'),
        pk=pk
    )
    total_cost = booking.calculate_total_cost()
    nights = booking.get_nights()
    return render(request, 'hotel/booking_detail.html', {
        'booking': booking,
        'total_cost': total_cost,
        'nights': nights,
    })


def booking_create(request):
    """Создание нового бронирования."""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save()
            messages.success(request, f'Бронирование #{booking.pk} успешно создано!')
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = BookingForm()
    return render(request, 'hotel/booking_form.html', {
        'form': form, 'title': 'Новое бронирование'
    })


def booking_update(request, pk):
    """Редактирование бронирования."""
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, f'Бронирование #{booking.pk} обновлено!')
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = BookingForm(instance=booking)
    return render(request, 'hotel/booking_form.html', {
        'form': form, 'title': f'Редактирование #{booking.pk}'
    })


def booking_delete(request, pk):
    """Удаление бронирования."""
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.delete()
        messages.success(request, 'Бронирование удалено.')
        return redirect('booking_list')
    return render(request, 'hotel/booking_confirm_delete.html', {'booking': booking})