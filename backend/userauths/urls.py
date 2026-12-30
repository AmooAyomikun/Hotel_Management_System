from django.urls import path
from django.contrib.auth import views as auth_views
from userauths import views

app_name = "userauths"

urlpatterns = [
    path("sign-up/", views.RegisterView, name="sign-up"),
    path("sign-in/", views.loginViewTemp, name="sign-in"),
    path("sign-out/", views.LogoutView, name="sign-out"),

    # Forgot password — custom views so we can show the link in DEBUG mode
    path("password-reset/", views.password_reset_request, name="password_reset"),
    path("password-reset/done/", views.password_reset_done, name="password_reset_done"),
    path("password-reset/diag/", views.password_reset_diag, name="password_reset_diag"),

    # Django built-ins handle the confirm + complete steps (token validation is complex)
    path("password-reset/confirm/<uidb64>/<token>/",
         auth_views.PasswordResetConfirmView.as_view(
             template_name="userauths/password_reset_confirm.html",
             success_url="/user/password-reset/complete/",
         ),
         name="password_reset_confirm"),

    path("password-reset/complete/",
         auth_views.PasswordResetCompleteView.as_view(
             template_name="userauths/password_reset_complete.html",
         ),
         name="password_reset_complete"),
]
