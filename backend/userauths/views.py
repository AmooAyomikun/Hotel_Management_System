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


