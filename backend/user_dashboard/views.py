from django.shortcuts import render, redirect, get_object_or_404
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
    # Only show paid bookings for accuracy
    bookings = Booking.objects.filter(user=request.user, payment_status="paid").order_by('-date')
    total_spent = bookings.aggregate(amount=models.Sum('total'))
    # Safely default None to 0
    if total_spent['amount'] is None:
        total_spent['amount'] = 0
    noti = get_notifications(request.user)

    context = {
        "bookings": bookings,
        "total_spent": total_spent,
        "noti": noti,
    }
    return render(request, "user_dashboard/dashboard.html", context)


@login_required
def bookings(request):
    bookings = Booking.objects.filter(user=request.user, payment_status="paid").order_by('-date')
    noti = get_notifications(request.user)

    context = {
        "bookings": bookings,
        "noti": noti,
    }
    return render(request, "user_dashboard/bookings.html", context)


@login_required
def booking_detail(request, booking_id):
    # Use get_object_or_404 — no crash on bad IDs or wrong user
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    noti = get_notifications(request.user)

    context = {
        "booking": booking,
        "noti": noti,
    }
    return render(request, "user_dashboard/booking_detail.html", context)


@login_required
def notifications(request):
    # Pass all notifications so the template can filter client-side
    all_notifications = Notification.objects.filter(user=request.user)
    noti = get_notifications(request.user)

    context = {
        "notifications": all_notifications,
        "noti": noti,
    }
    return render(request, "user_dashboard/notifications.html", context)


@login_required
def notification_mark_as_seen(request, id):
    noti = Notification.objects.filter(id=id, user=request.user).first()
    if noti:
        noti.seen = True
        noti.save()
    # Return JSON for AJAX calls, redirect for normal GET
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({"status": "ok"})
    return redirect("user_dashboard:notifications")


@login_required
def wallet(request):
    bookings = Booking.objects.filter(user=request.user, payment_status="paid")
    total_spent = bookings.aggregate(amount=models.Sum('total'))
    if total_spent['amount'] is None:
        total_spent['amount'] = 0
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
    bookmarks = Bookmark.objects.filter(user=request.user)
    noti = get_notifications(request.user)

    return render(request, "user_dashboard/bookmark.html", {
        "bookmark": bookmarks,
        "noti": noti,
    })


@login_required
def delete_bookmark(request, bid):
    # Scoped to request.user so users can only delete their own bookmarks
    bookmark = get_object_or_404(Bookmark, bid=bid, user=request.user)
    bookmark.delete()
    messages.success(request, "Bookmark deleted.")
    return redirect("user_dashboard:bookmark")


def add_to_bookmark(request):
    id = request.GET.get('id')
    hotel = get_object_or_404(Hotel, id=id)
    if request.user.is_authenticated:
        bookmark = Bookmark.objects.filter(user=request.user, hotel=hotel)
        if bookmark.exists():
            bookmark.first().delete()
            return JsonResponse({"data": "Bookmark Deleted", "icon": "success"})
        else:
            Bookmark.objects.create(user=request.user, hotel=hotel)
            return JsonResponse({"data": "Hotel Bookmarked", "icon": "success"})
    else:
        return JsonResponse({"data": "Login To Bookmark Hotel", "icon": "warning"})


@login_required
def profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    noti = get_notifications(request.user)

    if request.method == "POST":
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, "Profile updated successfully.")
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

    hotel = get_object_or_404(Hotel, id=id)

    # Validate rating is a valid integer within the RATING choices
    try:
        rating_int = int(rating)
        if rating_int not in range(1, 6):
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({"data": "Invalid rating value.", "icon": "error"})

    if Review.objects.filter(user=request.user, hotel=hotel).exists():
        return JsonResponse({"data": "You have already reviewed this hotel.", "icon": "warning"})

    Review.objects.create(
        user=request.user,
        rating=rating_int,
        hotel=hotel,
        review=review,
        active=True,
    )
    return JsonResponse({"data": "Review submitted — thank you!", "icon": "success"})


@login_required
def invoice(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    noti = get_notifications(request.user)
    context = {
        "booking": booking,
        "noti": noti,
    }
    return render(request, "user_dashboard/invoice.html", context)


@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)

    if booking.payment_status == "cancelled":
        messages.warning(request, "This booking has already been cancelled.")
        return redirect("user_dashboard:booking_detail", booking_id)

    if booking.payment_status != "paid":
        messages.error(request, "Only paid bookings can be cancelled.")
        return redirect("user_dashboard:booking_detail", booking_id)

    # Restore room availability
    for room in booking.room.all():
        room.is_available = True
        room.save()

    booking.payment_status = "cancelled"
    booking.is_active = False
    booking.save()

    # Create a cancellation notification
    Notification.objects.create(
        booking=booking,
        user=request.user,
        type="Booking Cancelled",
    )

    messages.success(request, f"Booking #{booking.booking_id} has been cancelled successfully.")
    return redirect("user_dashboard:bookings")
