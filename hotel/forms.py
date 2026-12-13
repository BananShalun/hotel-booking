from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User

from .models import Booking


class RegisterForm(UserCreationForm):
    """ЛР1/ЛР3: ФИО, Email, Логин, Пароль, Повтор пароля."""
    full_name = forms.CharField(
        label="ФИО", max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Иванов Иван Иванович"}),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"placeholder": "mail@example.com"}),
    )

    class Meta:
        model = User
        fields = ("full_name", "username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже зарегистрирован.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["full_name"][:150]
        user.email = self.cleaned_data["email"].lower()
        user.is_staff = False  # роль USER; ADMIN выдаёт преподаватель/суперюзер
        if commit:
            user.save()
        return user


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    """ЛР3: вход по логину ИЛИ email."""
    username = forms.CharField(label="Логин или Email")

    def clean(self):
        username = self.cleaned_data.get("username", "")
        if "@" in username:
            user = User.objects.filter(email__iexact=username).first()
            if user:
                self.cleaned_data["username"] = user.username
        return super().clean()


class BookingForm(forms.ModelForm):
    """ЛР2: серверная валидация. Поле user исключено — владелец = request.user."""

    class Meta:
        model = Booking
        fields = ("room_category", "guest_name", "check_in", "check_out", "services", "comment")
        widgets = {
            "check_in": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "check_out": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "comment": forms.Textarea(attrs={"rows": 3}),
            "services": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["check_in"].input_formats = ["%Y-%m-%d"]
        self.fields["check_out"].input_formats = ["%Y-%m-%d"]

    def clean(self):
        cleaned = super().clean()
        check_in = cleaned.get("check_in")
        check_out = cleaned.get("check_out")
        category = cleaned.get("room_category")

        if check_in and check_out:
            if check_out <= check_in:
                self.add_error("check_out", "Дата выезда должна быть строго позже даты заезда.")

        if check_in and check_out and category and check_out > check_in:
            overlap = Booking.objects.overlapping(
                check_in, check_out, exclude_pk=self.instance.pk
            ).filter(room_category=category).exclude(status="cancelled")
            if overlap.exists():
                raise forms.ValidationError(
                    f'Выбранные даты пересекаются с существующим бронированием '
                    f'категории "{category.name}".'
                )
        return cleaned