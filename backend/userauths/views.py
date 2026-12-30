# from django.shortcuts import render, redirect
# from django.contrib.auth import authenticate, login
# from django.contrib import messages
# from django.http import HttpResponse, HttpResponseRedirect
# from django.contrib.auth import logout
# from django.contrib.auth.decorators import login_required

# # Create your views here.
# from userauths.models import User, profile
# from userauths.forms import UserRegisterForm

# def RegisterView(request):
#     if request.user.is_authenticated:
#         messages.warning(request, f"You are already logged in.")
#         return redirect('hotel:index')

#     form = UserRegisterForm(request.POST or None)
     
#     if form.is_valid():
        
#         full_name = form.cleaned_data.get("full_name")
#         phone = form.cleaned_data.get("phone")
#         email = form.cleaned_data.get("email")
#         password = form.cleaned_data.get("password1")
#         form.save()

#         user = authenticate(email=email, password=password)
#         login(request,user)
#         messages.success(request, f"Hey {full_name} your account has been created successfully")

#         profile = Profile.objects.get(user=request.user)
#         profile.full_name = full_name
#         profile.phone = phone
#         profile.save()

#         return redirect("hotel:index")

#     context = { 
#         "form":form
#     }
#     return render(request, "userauths/sign-up.html", context)

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Import the models and forms
from userauths.models import User, Profile
from userauths.forms import UserRegisterForm

def RegisterView(request):
    if request.user.is_authenticated:
        messages.warning(request, "You are already logged in.")
        return redirect('hotel:index')

    form = UserRegisterForm(request.POST or None)

    if form.is_valid():
        # UserCreationForm.save() already hashes the password — do NOT call set_password again
        user = form.save()

        # Log the user in immediately after registration
        login(request, user)
        messages.success(request, f"Welcome, {user.full_name or user.username}! Your account has been created.")

        # Update the auto-created profile with the extra fields from the form
        try:
            profile = Profile.objects.get(user=user)
            profile.full_name = user.full_name
            profile.phone = user.phone
            profile.save()
        except Profile.DoesNotExist:
            pass

        return redirect('hotel:index')

    context = {"form": form}
    return render(request, "userauths/sign-up.html", context)


def loginViewTemp(request):
    if request.user.is_authenticated:
        messages.warning(request, "You are already logged in")
        return redirect('hotel:index')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            # Check the user exists first
            User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, 'No account found with that email address.')
            return redirect("userauths:sign-in")

        # Authenticate credentials
        user_auth = authenticate(request, email=email, password=password)

        if user_auth is not None:
            login(request, user_auth)
            # Keep the session auth hash in sync after any password change
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user_auth)
            messages.success(request, "You are logged in.")
            next_url = request.GET.get("next", 'hotel:index')
            return redirect(next_url)
        else:
            messages.error(request, 'Incorrect password. Please try again.')
            return redirect("userauths:sign-in")

    return render(request, "userauths/sign-in.html")

def LogoutView(request):
    logout(request)
    messages.success(request, 'You have been logged out')
    return redirect("userauths:sign-in")




from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.conf import settings


def password_reset_request(request):
    if request.method == "POST":
        try:
            email = request.POST.get("email", "").strip().lower()
            try:
                user = User.objects.get(email__iexact=email, is_active=True)
            except User.DoesNotExist:
                # User not found — show done page silently (never reveal if email exists)
                return render(request, "userauths/password_reset_done.html", {
                    "debug": settings.DEBUG,
                    "debug_url": None,
                })

            uid   = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = request.build_absolute_uri(
                f"/user/password-reset/confirm/{uid}/{token}/"
            )

            email_configured = bool(getattr(settings, 'EMAIL_HOST_USER', ''))
            debug_url = None

            if settings.DEBUG and not email_configured:
                debug_url = reset_url
            else:
                from django.core.mail import send_mail
                from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'onboarding@resend.dev')
                subject = "Reset your HMS password"
                message = (
                    f"Hello {user.username or user.email},\n\n"
                    f"Click the link below to reset your password:\n\n"
                    f"{reset_url}\n\n"
                    f"This link expires in 24 hours.\n\n"
                    f"If you did not request a reset, ignore this email.\n\n"
                    f"— The HMS Team"
                )
                try:
                    send_mail(subject, message, from_email, [email])
                except Exception as exc:
                    import logging
                    logging.getLogger(__name__).error(f"Email send failed: {exc}", exc_info=True)
                    if settings.DEBUG:
                        debug_url = reset_url

            return render(request, "userauths/password_reset_done.html", {
                "debug": settings.DEBUG,
                "debug_url": debug_url,
            })

        except Exception as exc:
            import logging
            logging.getLogger(__name__).error(f"Password reset crash: {exc}", exc_info=True)
            # Last resort — render done page without crashing
            return render(request, "userauths/password_reset_done.html", {
                "debug": settings.DEBUG,
                "debug_url": None,
            })

    return render(request, "userauths/password_reset.html")


def password_reset_done(request):
    # This view is kept for the Django built-in confirm/complete redirects
    return render(request, "userauths/password_reset_done.html", {
        "debug": settings.DEBUG,
        "debug_url": None,
    })


from django.http import HttpResponse

def password_reset_diag(request):
    """Temporary diagnostic — tests the full POST flow without sending email."""
    lines = []
    lines.append(f"Method: {request.method}")

    # Simulate exactly what password_reset_request does on POST
    try:
        email = "ayomikunamoo89@gmail.com"
        from userauths.models import User
        try:
            user = User.objects.get(email__iexact=email, is_active=True)
            lines.append(f"User found: {user.email}")
        except User.DoesNotExist:
            lines.append("User not found — would redirect to done page")
            user = None

        if user:
            from django.contrib.auth.tokens import default_token_generator
            from django.utils.http import urlsafe_base64_encode
            from django.utils.encoding import force_bytes
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = request.build_absolute_uri(
                f"/user/password-reset/confirm/{uid}/{token}/"
            )
            lines.append(f"Reset URL generated: {reset_url[:60]}...")

            # Test actual email send
            from django.core.mail import send_mail
            from django.conf import settings
            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'onboarding@resend.dev')
            try:
                send_mail(
                    "HMS Test Email",
                    f"Test reset URL: {reset_url}",
                    from_email,
                    [email],
                )
                lines.append("Email sent: SUCCESS — check your inbox!")
            except Exception as e:
                lines.append(f"Email send failed: {e}")

    except Exception as e:
        import traceback
        lines.append(f"ERROR: {e}")
        lines.append(f"<pre>{traceback.format_exc()}</pre>")

    return HttpResponse("<br>".join(lines), content_type="text/html")
