from django import forms
from django.core.exceptions import ValidationError
from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = [
            'user', 'room_category', 'guest_name', 'check_in', 'check_out',
            'status', 'comment', 'services'
        ]
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
            'comment': forms.Textarea(attrs={'rows': 4}),
        }

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        room_category = cleaned_data.get('room_category')

        if check_in and check_out and room_category:
            if check_out <= check_in:
                raise ValidationError({
                    'check_out': 'Дата выезда должна быть строго позже даты заезда.'
                })

            overlapping = Booking.objects.overlapping(
                check_in, check_out, exclude_pk=self.instance.pk
            ).filter(room_category=room_category)

            if overlapping.exists():
                raise ValidationError(
                    f'Выбранные даты пересекаются с существующим бронированием '
                    f'категории "{room_category.name}".'
                )

        return cleaned_data