from django.urls import path
from django.contrib.auth import views as auth_views

from . import views
from .forms import EmailOrUsernameAuthenticationForm

urlpatterns = [
    path("", views.home, name="home"),
    path("catalog/", views.catalog, name="catalog"),

    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(
        template_name="hotel/login.html",
        authentication_form=EmailOrUsernameAuthenticationForm,
        redirect_authenticated_user=True,
    ), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    path("my/", views.my_bookings, name="my_bookings"),
    path("bookings/", views.booking_list, name="booking_list"),
    path("bookings/create/", views.booking_create, name="booking_create"),
    path("bookings/<int:pk>/", views.booking_detail, name="booking_detail"),
    path("bookings/<int:pk>/edit/", views.booking_update, name="booking_update"),
    path("bookings/<int:pk>/delete/", views.booking_delete, name="booking_delete"),
    path("bookings/<int:pk>/status/", views.booking_status, name="booking_status"),
]