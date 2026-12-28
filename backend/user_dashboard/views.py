from django.shortcuts import render, redirect
from django.db import models
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse

from hotel.models import Booking, Notification, Bookmark, Hotel, Review
from userauths.models import Profile, User
from userauths.forms import ProfileUpdateForm, UserUpdateForm


def get_notifications(user):
    """Return unseen notifications for a logged-in user, or an empty queryset."""
    if user.is_authenticated:
        return Notification.objects.filter(user=user, seen=False)
    return Notification.objects.none()


@login_required
def dashboard(request):
    bookings = Booking.objects.filter(user=request.user)
    total_spent = Booking.objects.filter(user=request.user, payment_status="paid").aggregate(amount=models.Sum('total'))
    noti = get_notifications(request.user)

    context = {
        "bookings": bookings,
        "total_spent": total_spent,
        "noti": noti,
    }
    return render(request, "user_dashboard/dashboard.html", context)


@login_required
def bookings(request):
    bookings = Booking.objects.filter(user=request.user, payment_status="paid")
    noti = get_notifications(request.user)

    context = {
        "bookings": bookings,
        "noti": noti,
    }
    return render(request, "user_dashboard/bookings.html", context)


@login_required
def booking_detail(request, booking_id):
    booking = Booking.objects.get(booking_id=booking_id, user=request.user, payment_status="paid")
    noti = get_notifications(request.user)

    context = {
        "booking": booking,
        "noti": noti,
    }
    return render(request, "user_dashboard/booking_detail.html", context)


@login_required
def notifications(request):
    notifications = Notification.objects.filter(user=request.user, seen=False)
    noti = get_notifications(request.user)

    context = {
        "notifications": notifications,
        "noti": noti,
    }
    return render(request, "user_dashboard/notifications.html", context)


@login_required
def notification_mark_as_seen(request, id):
    noti = Notification.objects.filter(id=id, user=request.user).first()
    if noti:
        noti.seen = True
        noti.save()
        messages.success(request, "Notification marked as seen.")
    return redirect("user_dashboard:notifications")


@login_required
def wallet(request):
    bookings = Booking.objects.filter(user=request.user, payment_status="paid")
    total_spent = Booking.objects.filter(user=request.user, payment_status="paid").aggregate(amount=models.Sum('total'))
    wallet_balance = request.user.profile.wallet
    noti = get_notifications(request.user)

    context = {
        "bookings": bookings,
        "total_spent": total_spent,
        "wallet_balance": wallet_balance,
        "noti": noti,
    }
    return render(request, "user_dashboard/wallet.html", context)


@login_required
def bookmark(request):
    bookmark = Bookmark.objects.filter(user=request.user)
    noti = get_notifications(request.user)

    return render(request, "user_dashboard/bookmark.html", {
        "bookmark": bookmark,
        "noti": noti,
    })


@login_required
def delete_bookmark(request, bid):
    bookmark = Bookmark.objects.filter(bid=bid)
    bookmark.delete()
    messages.success(request, "Bookmark Deleted")
    return redirect("user_dashboard:bookmark")


def add_to_bookmark(request):
    id = request.GET.get('id')
    hotel = Hotel.objects.get(id=id)
    if request.user.is_authenticated:
        bookmark = Bookmark.objects.filter(user=request.user, hotel=hotel)
        if bookmark.exists():
            Bookmark.objects.get(user=request.user, hotel=hotel).delete()
            return JsonResponse({"data": "Bookmark Deleted", "icon": "success"})
        else:
            Bookmark.objects.create(user=request.user, hotel=hotel)
            return JsonResponse({"data": "Hotel Bookmarked", "icon": "success"})
    else:
        return JsonResponse({"data": "Login To Bookmark Hotel", "icon": "warning"})


@login_required
def profile(request):
    profile = Profile.objects.get(user=request.user)
    noti = get_notifications(request.user)

    if request.method == "POST":
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, "Profile Updated Successfully")
            return redirect("user_dashboard:profile")
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)

    context = {
        "profile": profile,
        "u_form": u_form,
        "p_form": p_form,
        "noti": noti,
    }
    return render(request, "user_dashboard/profile.html", context)


@login_required
def password_changed(request):
    return render(request, "user_dashboard/password-changed.html")


@login_required
def add_review(request):
    id = request.GET.get('id')
    rating = request.GET.get('rating')
    review = request.GET.get('review')

    if not all([id, rating, review]):
        return JsonResponse({"data": "Missing fields.", "icon": "error"})

    hotel = Hotel.objects.get(id=id)

    if Review.objects.filter(user=request.user, hotel=hotel).exists():
        return JsonResponse({"data": "You have already reviewed this hotel.", "icon": "warning"})

    Review.objects.create(
        user=request.user,
        rating=rating,
        hotel=hotel,
        review=review,
    )
    return JsonResponse({"data": "Review submitted — thank you!", "icon": "success"})
