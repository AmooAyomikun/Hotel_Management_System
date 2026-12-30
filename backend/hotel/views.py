from django.shortcuts import render, redirect, get_object_or_404
from hotel.models import Hotel, Booking, ActivityLog, StaffOnDuty, Room, RoomType, HotelGallery, HotelFeatures, Notification, HotelFaqs, Coupon, Bookmark, Review
from django.contrib import messages
from django.http import JsonResponse
from django.http import HttpResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone


from decimal import Decimal
from django.conf import settings
import stripe

from django.urls  import reverse


from datetime import datetime

from hotel.management.commands.update_coordinates import geocode_address
# def get_nearby_hotels_by_address(address, radius=5000):
#     lat, lon = geocode_address(address)
#     if lat and lon:
#         hotels = Hotel.objects.raw('''
#             SELECT * FROM yourapp_hotel
#             WHERE ST_DistanceSphere(POINT(longitude, latitude), POINT(%s, %s)) < %s
#         ''', [lon, lat, radius])
#         return hotels
#     return None

def index(request):
    hotels = Hotel.objects.filter(status="Live")
    context = {
        "hotels": hotels,
        "address": "",
    }
    return render(request, "hotel/hotel.html", context)

# Create your views here.

def hotel_detail(request, slug):
    hotel = get_object_or_404(Hotel, status="Live", slug=slug)

    if request.user.is_authenticated:
        bookmark = Bookmark.objects.filter(user=request.user, hotel=hotel)
    else:
        bookmark = None

    all_reviews = Review.objects.filter(hotel=hotel)

    try:
        reviews = Review.objects.filter(user=request.user, hotel=hotel)
    except Exception:
        reviews = None

    room_types = RoomType.objects.filter(hotel=hotel)

    context = {
        "hotel": hotel,
        "bookmark": bookmark,
        "reviews": reviews,
        "all_reviews": all_reviews,
        "room_types": room_types,
        "public_coupons": Coupon.objects.filter(make_public=True, active=True),
    }
    return render(request, 'hotel/hotel_detail.html', context)


def room_type_detail(request, slug, rt_slug):
    hotel = get_object_or_404(Hotel, status="Live", slug=slug)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)
    room_types = RoomType.objects.filter(hotel=hotel)

    id = request.GET.get("hotel-id")
    checkin = request.GET.get("checkin")
    checkout = request.GET.get("checkout")
    adult = request.GET.get("adult")
    children = request.GET.get("children")
    room_type_ = request.GET.get("room-type")

    if not all([checkin, checkout]):
        messages.warning(request, "Please enter your booking data to check availability.")
        return redirect("hotel:hotel_detail", slug)

    # Find rooms that are already booked (paid + active) with overlapping dates
    from datetime import datetime as dt
    checkin_date  = dt.strptime(checkin, "%Y-%m-%d").date()
    checkout_date = dt.strptime(checkout, "%Y-%m-%d").date()

    # A booking overlaps if: booking.check_in_date < requested checkout
    #                    AND booking.check_out_date > requested checkin
    booked_room_ids = Booking.objects.filter(
        hotel=hotel,
        room_type=room_type,
        payment_status="paid",
        is_active=True,
        check_in_date__lt=checkout_date,
        check_out_date__gt=checkin_date,
    ).values_list("room__id", flat=True)

    # Available = physically available AND not booked in the requested period
    rooms = Room.objects.filter(
        room_type=room_type,
        is_available=True,
    ).exclude(id__in=booked_room_ids)

    context = {
        "hotel": hotel,
        "room_type": room_type,
        "rooms": rooms,
        "room_types": room_types,
        "checkin": checkin,
        "checkout": checkout,
        "adult": adult,
        "children": children,
        "id": id,
        "room_type_": room_type_,
    }

    return render(request, "hotel/room_type_detail.html", context)

def selected_rooms(request):
    total = 0  
    room_count = 0
    total_days = 0
    adult = 0 
    children = 0 
    checkin = "" 
    checkout = "" 
    children = 0 
    
    if 'selection_data_obj' in request.session:
        if request.method == "POST":
            for h_id, item in request.session['selection_data_obj'].items():
                id = int(item['hotel_id'])
                # hotel_id = int(item['hotel_id'])
                checkin = item["checkin"]
                checkout = item["checkout"]
                adult = int(item["adult"])
                children = int(item["children"])
                room_type_ = item["room_type"]
                room_id = int(item["room_id"])
                
                user = request.user
                hotel = Hotel.objects.get(id=id)
                room = Room.objects.get(id=room_id)
                room_type = RoomType.objects.get(id=room_type_)

            date_format = "%Y-%m-%d"
            checkin_date = datetime.strptime(checkin, date_format)
            checout_date = datetime.strptime(checkout, date_format)
            time_difference = checout_date - checkin_date
            total_days = time_difference.days

            full_name = request.POST.get("full_name")
            email = request.POST.get("email")
            phone = request.POST.get("phone")

            booking = Booking.objects.create(
                hotel=hotel,
                room_type=room_type,
                check_in_date=checkin,
                check_out_date=checkout,
                total_days=total_days,
                num_adults=adult,
                num_children=children,
                full_name=full_name,
                email=email,
                phone=phone,
                user=request.user if request.user.is_authenticated else None,
                payment_status="processing",
            )

            if request.user.is_authenticated:
                booking.user = request.user
                booking.save()

            for h_id, item in request.session['selection_data_obj'].items():
                room_id = int(item["room_id"])
                room = Room.objects.get(id=room_id)
                booking.room.add(room)

                days = total_days
                price = room_type.price
                total += float(price) * days

            booking.total += float(total)
            booking.before_discount += float(total)
            booking.save()

            return redirect("hotel:checkout", booking.booking_id)

        hotel = None
        for h_id, item in request.session['selection_data_obj'].items():
            id = int(item['hotel_id'])
            hotel_id = int(item['hotel_id'])

            checkin = item["checkin"]
            checkout = item["checkout"]
            adult = int(item["adult"])
            children = int(item["children"])
            room_type_ = item["room_type"]
            room_id = int(item["room_id"])  

            # user = request.user
            # hotel = Hotel.objects.get(id=id)
            # room = Room.objects.get(id=room_id)
            room_type = RoomType.objects.get(id=room_type_)

            date_format = "%Y-%m-%d"
            checkin_date = datetime.strptime(checkin, date_format)
            checout_date = datetime.strptime(checkout, date_format)
            time_difference = checout_date - checkin_date
            total_days = time_difference.days 

            room_count += 1
            days = total_days
            price = room_type.price

            total += float(price) * days

            hotel = Hotel.objects.get(id=id)

        room_types = RoomType.objects.filter(hotel=hotel) if hotel else RoomType.objects.none()

        # Pre-fill billing details from logged-in user's profile
        prefill_name = ""
        prefill_email = ""
        prefill_phone = ""
        if request.user.is_authenticated:
            prefill_name  = request.user.profile.full_name or request.user.get_full_name() or ""
            prefill_email = request.user.email or ""
            prefill_phone = request.user.profile.phone or ""

        context = {
            "data": request.session['selection_data_obj'],
            "total_selected_items": len(request.session['selection_data_obj']),
            "total": total,
            "total_days": total_days,
            "adult": adult,
            "children": children,
            "checkin": checkin,
            "checkout": checkout,
            "hotel": hotel,
            "room_types": room_types,
            "current_room_type": room_type,
            "prefill_name": prefill_name,
            "prefill_email": prefill_email,
            "prefill_phone": prefill_phone,
        }
        return render(request, "hotel/selected_rooms.html", context)

                   
    else:
        messages.warning(request, "No selected rooms yet")
        return redirect("/")

# def checkout(request, booking_id):
#     booking = Booking.objects.get(booking_id=booking_id)
#     if request.method == "POST":
#         code = request.POST.get("code")
#         try:
#             coupon = Coupon.objects.get(code__iexact=code, active=True)
#             if coupon in booking.coupons.all():
#                 messages.warning(request, "Coupon Already Activated")
#                 return redirect("hotel:checkout", booking.booking_id)
#             else:
#                 if coupon.type == "Percentage":
#                     discount = booking.total * coupon.discount / 100
#                 else:
#                     discount = coupon.discount

#                     booking.coupons.add(coupon)
#                     booking.total -= discount
#                     booking.saved += discount
#                     booking.save()

                
#                     messages.success(request, "Coupon Activated")
#                     return redirect("hotel:checkout", booking.booking_id)
#         except:
#             messages.error(request, "Coupon Does Not Exists")
#             return redirect("hotel:checkout", booking.booking_id)
#     context={
#         "booking":booking
#     }
#     return render(request, "hotel/checkout.html", context)
def checkout(request, booking_id):
    booking = Booking.objects.get(booking_id=booking_id)
    if request.method == "POST":
        code = request.POST.get("code")
        try:
            coupon = Coupon.objects.get(code__iexact=code, active=True)
            if coupon in booking.coupons.all():
                messages.warning(request, "Coupon Already Activated")
                return redirect("hotel:checkout", booking.booking_id)
            else:
                if coupon.type == "Percentage":
                    discount = booking.total * coupon.discount / 100
                else:
                    discount = coupon.discount

                booking.coupons.add(coupon)
                booking.total -= discount
                booking.saved += discount
                booking.save()

                messages.success(request, "Coupon Activated")
                return redirect("hotel:checkout", booking.booking_id)
        except Coupon.DoesNotExist:
            messages.error(request, "Coupon Does Not Exist")
            return redirect("hotel:checkout", booking.booking_id)
    context = {
        "booking": booking,
        "flutterwave_public_key": settings.FLUTTERWAVE_PUBLIC_KEY,
        "paystack_public_key": settings.PAYSTACK_PUBLIC_KEY,
    }
    return render(request, "hotel/checkout.html", context)

def payment_success(request, booking_id):
    booking = None
    success_id = request.GET.get('success_id')
    booking_total = request.GET.get('booking_total')

    try:
        booking = Booking.objects.get(booking_id=booking_id)
    except Booking.DoesNotExist:
        messages.error(request, "Booking not found.")
        return redirect("hotel:index")

    if success_id and booking_total:
        success_id = success_id.rstrip("/")
        booking_total = booking_total.rstrip("/")

        try:
            booking = Booking.objects.get(booking_id=booking_id, success_id=success_id)
        except Booking.DoesNotExist:
            messages.error(request, "Invalid booking reference.")
            return redirect("hotel:index")

        if booking.total == Decimal(booking_total):
            if booking.payment_status == "processing":
                booking.payment_status = "paid"
                booking.is_active = True
                booking.save()

                # Mark all booked rooms as unavailable
                for room in booking.room.all():
                    room.is_available = False
                    room.save()

                # Only create a notification if the user is authenticated
                if request.user.is_authenticated:
                    Notification.objects.create(
                        booking=booking,
                        user=request.user,
                        type="Booking Confirmed",
                    )

                if 'selection_data_obj' in request.session:
                    del request.session['selection_data_obj']
            else:
                messages.success(request, "Payment already processed — thanks for your patronage.")
        else:
            messages.error(request, "Error: Payment amount mismatch detected.")

    context = {
        "booking": booking
    }
    return render(request, "hotel/payment_success.html", context)

def payment_failed(request, booking_id):
   return render(request, "hotel/payment_failed_html.html")

@csrf_exempt
def update_room_status(request):
    today = timezone.now().date()

    booking = Booking.objects.filter(is_active=True, payment_status="paid")   
    for b in booking:
        if b.checked_in_tracker != True:
            if b.check_in_date > today:
                b.checked_in_tracker = False
                b.checked_in = False
                b.save()

                for r in b.room.all():
                    r.is_available = True
                    r.save()
                

            else:
                b.checked_in_tracker = True
                b.checked_in = True
                b.save()

                for r in b.room.all():
                    r.is_available = False
                    r.save()
        else:
            if b.check_out_date > today:
                b.checked_out_tracker = False
                b.checked_in = False
                b.save()

                for r in b.room.all():
                    r.is_available = False
                    r.save()

            else:
                b.checked_out_tracker = True
                b.checked_in = True
                b.save()

                for r in b.room.all():
                    r.is_available = True
                    r.save()
    
    return HttpResponse(today)

stripe.api_key = settings.STRIPE_SECRET_KEY

@csrf_exempt
def create_checkout_session(request, booking_id):
    # request_data = json.loads(request.body)
    # booking = Booking.objects.get(Booking, booking_id=booking_id)
    booking = Booking.objects.get(booking_id=booking_id)

    stripe.api_key = settings.STRIPE_SECRET_KEY

    checkout_session = stripe.checkout.Session.create(
        customer_email = booking.email,
        payment_method_types=['card'],
        line_items=[
            {
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': booking.full_name,
                    },
                    'unit_amount': int(booking.total * 100),
                },
                'quantity': 1,
            }
        ],
        mode='payment',
        success_url=request.build_absolute_uri(reverse('hotel:success', args=[booking.booking_id])) + "?session_id={CHECKOUT_SESSION_ID}&success_id="+booking.success_id+'&booking_total='+str(booking.total),
        cancel_url=request.build_absolute_uri(reverse('hotel:failed', args=[booking.booking_id]))+ "?session_id={CHECKOUT_SESSION_ID}",
    )

    booking.payment_status = "processing"
    booking.stripe_payment_intent = checkout_session['id']
    booking.save()

    print("checkout_session ==============", checkout_session)
    return JsonResponse({'sessionId': checkout_session.id})

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from userauths.forms import HotelForm
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect


@login_required
def hotelier_add_hotel(request):
    if request.method == 'POST':
        form = HotelForm(request.POST, request.FILES)
        if form.is_valid():
            hotel = form.save(commit=False)
            hotel.user = request.user
            hotel.status = "In Review"
            hotel.save()

            # Geocode the address to populate lat/lng so the hotel
            # appears in geo-based search results once approved
            try:
                from hotel.management.commands.update_coordinates import geocode_address
                lat, lon = geocode_address(hotel.address)
                if lat and lon:
                    hotel.latitude = lat
                    hotel.longitude = lon
                    hotel.save()
            except Exception:
                pass  # Geocoding failure should never block hotel creation

            return redirect('hotel:hotel_submitted', hotel.slug)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = HotelForm()
    return render(request, 'hotel/hotelier_add_hotel.html', {'form': form})


@login_required
def hotel_submitted(request, slug):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    return render(request, 'hotel/hotel_submitted.html', {'hotel': hotel})


# from hotel.management.commands.update_coordinates import geocode_address
# def get_nearby_hotels_by_address(address, radius=5000):
#     lat, lon = geocode_address(address)
#     if lat and lon:
#         hotels = Hotel.objects.raw('''
#             SELECT * FROM hotel_hotel
#             WHERE ST_DistanceSphere(
#                 ST_MakePoint(longitude, latitude)::geography,
#                 ST_MakePoint(%s, %s)::geography
#             ) < %s
#         ''', [lon, lat, radius])
#         return hotels
#     return None

# def get_nearby_hotels_by_address(address, radius=5000):
#     lat, lon = geocode_address(address)
#     if lat and lon:
#         hotels = Hotel.objects.raw('''
#             SELECT *, (
#                 6371000 * acos(
#                     cos(radians(%s)) * cos(radians(latitude)) * cos(radians(longitude) - radians(%s)) +
#                     sin(radians(%s)) * sin(radians(latitude))
#                 )
#             ) AS distance
#             FROM hotel_hotel
#             WHERE (
#                 6371000 * acos(
#                     cos(radians(%s)) * cos(radians(latitude)) * cos(radians(longitude) - radians(%s)) +
#                     sin(radians(%s)) * sin(radians(latitude))
#                 )
#             ) < %s
#             ORDER BY distance
#         ''', [lat, lon, lat, lat, lon, lat, radius])
#         return hotels
#     return None


# def search_hotels_view(request):
#     address = request.GET.get('address')
#     hotels = None
#     if address:
#         hotels = get_nearby_hotels_by_address(address)
#     else:
#         messages.info(request, 'Please enter an address to search for hotels.')
    
#     return render(request, "hotel/hotel.html",  {'hotels': hotels})

# def search_hotels_view(request):
#     address = request.GET.get('address')  # Address input from user
#     hotels = None  # Initialize hotels as None

#     if address:
#         hotels = get_nearby_hotels_by_address(address)
    
#     context = {
#         'hotels': hotels,
#     }
#     return render(request, "hotel/hotel.html", {'hotels': hotels, 'address': address})
# def search_hotels_view(request):
#     address = request.GET.get('address')  # Address input from user

#     # Initialize hotels as None, so no hotels are shown initially
#     hotels = None

#     if address:  # Only search when the address is provided
#         hotels = get_nearby_hotels_by_address(address)

#     context = {
#         'hotels': hotels,  # This will be None if no address is searched
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)


# def search_hotels_view(request):
#     address = request.GET.get('address')  # Address input from user
#     hotels = []  # Initialize hotels as an empty list

#     if address:  # Only search when the address is provided
#         hotels = get_nearby_hotels_by_address(address) or []  # Ensure hotels is an empty list if nothing is found

#     context = {
#         'hotels': hotels,  # This will be an empty list if no address is searched or no hotels found
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)

# views.py
# from django.shortcuts import render
# from .models import Hotel

# def search_hotels_view(request):
#     address = request.GET.get('address', '')  # Get the entered address
#     if address:
#         hotels = Hotel.objects.filter(address__icontains=address)  # Case-insensitive partial match
#     else:
#         hotels = Hotel.objects.all()  # Default to all hotels if no address is entered

#     context = {
#         'hotels': hotels,  # This will be an empty list if no address is searched or no hotels found
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)
    
import requests
from django.conf import settings
# from hotel.settings  import GEOAPIFY_API_KEY 
from django.shortcuts import render
from hotel.models import Hotel
geoapify_key = settings.GEOAPIFY_API_KEY
# geoapify_url = f"https://api.geoapify.com/v2/places?categories=accommodation.hotel&text={address}&apiKey={b6c977ce7ff54985a263958fcb4ca782}"



# def search_hotels_view(request):
#     address = request.GET.get('address', '')  # Get the entered address
#     hotels = []

#     if address:
#         # First, check for hotels in the database
#         hotels = Hotel.objects.filter(address__icontains=address)
        
#         # If no hotels found in the database, call Geoapify API
#         if not hotels:
#             geoapify_key = settings.GEOAPIFY_API_KEY
#             geoapify_url = f"https://api.geoapify.com/v2/places?categories=accommodation.hotel&text={address}&apiKey={geoapify_key}"
#             print("Geoapify Request URL:", geoapify_url)
#             response = requests.get(geoapify_url)
#             response = requests.get(geoapify_url)
#             print("Geoapify Response Status Code:", response.status_code)
#             data = response.json()
#             print("Geoapify Response Data:", data)
#             data = response.json()

#             # Process Geoapify API response
#             hotels = []
#             if 'features' in data:
#                 for feature in data['features']:
#                     properties = feature['properties']
#                     hotel_info = {
#                         'name': properties.get('name', 'Unknown'),
#                         'address': properties.get('formatted', 'No address'),
#                         'rating': properties.get('rating', 'No rating'),
#                         'reviews': properties.get('reviews', 'No reviews'),
#                         'image': properties.get('icon', 'No image')
#                     }
#                     hotels.append(hotel_info)

#     context = {
#         'hotels': hotels,  # This will be an empty list if no address is searched or no hotels found
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)

import requests
from django.conf import settings
from django.shortcuts import render
from .models import Hotel
from hotel.management.commands.update_coordinates import geocode_address

# def search_hotels_view(request):
#     address = request.GET.get('address', '')  # Get the entered address
#     hotels = Hotel.objects.filter(address__icontains=address) if address else Hotel.objects.all()
    
#     # If no hotels found in the database, search via Geoapify API
#     if address and not hotels.exists():
#         lat, lon = geocode_address(address)  # Get latitude and longitude of the address
        
#         if lat and lon:
#             # Construct Geoapify API URL for nearby hotels
#             geoapify_url = (
#                 f"https://api.geoapify.com/v2/places?categories=accommodation.hotel&filter=circle:{lon},{lat},5000"
#                 f"&limit=10&apiKey={settings.GEOAPIFY_API_KEY}"
#             )
#             response = requests.get(geoapify_url)
            
#             # Check if the API call was successful
#             if response.status_code == 200:
#                 geoapify_data = response.json()
#                 hotels = []
                
#                 # Parse the Geoapify response and format hotels
#                 for feature in geoapify_data.get('features', []):
#                     properties = feature.get('properties', {})
#                     hotel = {
#                         'name': properties.get('name'),
#                         'address': properties.get('formatted'),
#                         'reviews': properties.get('reviews', 'N/A'),  # Add reviews if available
#                         'rating': properties.get('rating', 'N/A'),    # Add rating if available
#                         'distance': feature.get('distance', 0),       # Distance from the searched address
#                         'image': None  # Geoapify may not return an image; set as None or a placeholder
#                     }
#                     hotels.append(hotel)
#             else:
#                 hotels = []  # Handle case if API fails to return data
#         else:
#             hotels = []  # No latitude/longitude available for the searched address
    
#     context = {
#         'hotels': hotels,
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)
# import requests
# from django.conf import settings
# from django.shortcuts import render
# from .models import Hotel
# # from hotel.management.commands.update_coordinates import geocode_address
# from geopy.distance import geodesic  

# def search_hotels_view(request):
#     address = request.GET.get('address', '')  # Get the entered address
#     hotels = Hotel.objects.filter(address__icontains=address) if address else Hotel.objects.all()
    
#     if not hotels.exists() and address:
#         lat, lon = geocode_address(address)  # Get latitude and longitude of the address
        
#         if lat and lon:
#             # Find the nearest hotel in the database to the searched address
#             nearest_hotel = find_nearest_hotel(lat, lon)
#             if nearest_hotel:
#                 hotels = [{
#                     'name': nearest_hotel.name,
#                     'address': nearest_hotel.address,
#                     'reviews': 'N/A',
#                     'rating': 'N/A',
#                     'distance': calculate_distance(lat, lon, nearest_hotel.latitude, nearest_hotel.longitude),
#                     'image': None
#                 }]
#             else:
#                 hotels = []  # No hotels found in the database
#         else:
#             hotels = []  # No latitude/longitude available for the searched address
#     else:
#         # Convert queryset to list of dictionaries for rendering
#         hotels = [{
#             'name': hotel.name,
#             'address': hotel.address,
#             'reviews': 'N/A',
#             'rating': 'N/A',
#             'distance': 0,
#             'image': None
#         } for hotel in hotels]
    
#     context = {
#         'hotels': hotels,
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)

# def find_nearest_hotel(lat, lon):
#     nearest_hotel = None
#     min_distance = float('inf')
#     for hotel in Hotel.objects.all():
#         distance = calculate_distance(lat, lon, hotel.latitude, hotel.longitude)
#         if distance < min_distance:
#             min_distance = distance
#             nearest_hotel = hotel
#     return nearest_hotel

# def calculate_distance(lat1, lon1, lat2, lon2):
#     return geodesic((lat1, lon1), (lat2, lon2)).meters

from django.shortcuts import render
from .models import Hotel
from hotel.management.commands.update_coordinates import geocode_address
from geopy.distance import geodesic

def search_hotels_view(request):
    address = request.GET.get('address', '').strip()
    hotels = Hotel.objects.filter(status="Live")

    if address:
        # Step 1 — text match first (fast, no API call)
        text_results = hotels.filter(address__icontains=address)

        if text_results.exists():
            hotels = text_results
        else:
            # Step 2 — geocode the address and find hotels within ~20km radius
            try:
                lat, lon = geocode_address(address)
                if lat and lon:
                    # Filter hotels that have coordinates stored
                    hotels_with_coords = hotels.exclude(latitude__isnull=True).exclude(longitude__isnull=True)

                    nearby_ids = []
                    for hotel in hotels_with_coords:
                        distance = calculate_distance(lat, lon, hotel.latitude, hotel.longitude)
                        if distance <= 20000:  # 20km radius
                            nearby_ids.append(hotel.id)

                    if nearby_ids:
                        hotels = Hotel.objects.filter(id__in=nearby_ids, status="Live")
                    else:
                        hotels = Hotel.objects.none()
                else:
                    hotels = Hotel.objects.none()
            except Exception:
                # If Geoapify fails (network error, quota exceeded etc.), fall back to empty
                hotels = Hotel.objects.none()

    context = {
        'hotels': hotels,
        'address': address,
    }
    return render(request, "hotel/hotel.html", context)

def find_nearest_hotel(lat, lon):
    nearest_hotel = None
    min_distance = float('inf')
    for hotel in Hotel.objects.all():
        distance = calculate_distance(lat, lon, hotel.latitude, hotel.longitude)
        if distance < min_distance:
            min_distance = distance
            nearest_hotel = hotel
    return nearest_hotel

def calculate_distance(lat1, lon1, lat2, lon2):
    return geodesic((lat1, lon1), (lat2, lon2)).meters

# def search_hotels_view(request):
#     address = request.GET.get('address', '')  # Get the entered address
#     hotels = Hotel.objects.filter(address__icontains=address) if address else Hotel.objects.all()
    
#     if not hotels.exists() and address:
#         lat, lon = geocode_address(address)  # Get latitude and longitude of the address
        
#         if lat and lon:
#             # Construct Geoapify API URL for nearby hotels
#             geoapify_url = (
#                 f"https://api.geoapify.com/v2/places?categories=accommodation.hotel&filter=circle:{lon},{lat},5000"
#                 f"&limit=10&apiKey={settings.GEOAPIFY_API_KEY}"
#             )
#             response = requests.get(geoapify_url)
            
#             if response.status_code == 200:
#                 geoapify_data = response.json()
#                 geoapify_hotels = []
                
#                 # Parse the Geoapify response and format hotels
#                 for feature in geoapify_data.get('features', []):
#                     properties = feature.get('properties', {})
#                     hotel = {
#                         'name': properties.get('name'),
#                         'address': properties.get('formatted'),
#                         'reviews': properties.get('reviews', 'N/A'),
#                         'rating': properties.get('rating', 'N/A'),
#                         'distance': feature.get('distance', 0),
#                         'image': None
#                     }
#                     geoapify_hotels.append(hotel)
                
#                 # Find the nearest hotel in the database
#                 nearest_hotel = find_nearest_hotel(lat, lon)
#                 if nearest_hotel:
#                     # Add the nearest hotel to the results
#                     nearest_hotel_info = {
#                         'name': nearest_hotel.name,
#                         'address': nearest_hotel.address,
#                         'reviews': 'N/A',
#                         'rating': 'N/A',
#                         'distance': calculate_distance(lat, lon, nearest_hotel.latitude, nearest_hotel.longitude),
#                         'image': None
#                     }
#                     geoapify_hotels.append(nearest_hotel_info)
#             else:
#                 geoapify_hotels = []  # Handle case if API fails to return data
#         else:
#             geoapify_hotels = []  # No latitude/longitude available for the searched address
#         hotels = geoapify_hotels
    
#     context = {
#         'hotels': hotels,
#         'address': address,
#     }
#     return render(request, "hotel/hotel.html", context)

# def find_nearest_hotel(lat, lon):
#     # Implement the logic to find the nearest hotel in the database
#     nearest_hotel = None
#     min_distance = float('inf')
#     for hotel in Hotel.objects.all():
#         distance = calculate_distance(lat, lon, hotel.latitude, hotel.longitude)
#         if distance < min_distance:
#             min_distance = distance
#             nearest_hotel = hotel
#     return nearest_hotel

# def calculate_distance(lat1, lon1, lat2, lon2):
#     # Implement the Haversine formula or use a library to calculate the distance
#     from geopy.distance import geodesic
#     return geodesic((lat1, lon1), (lat2, lon2)).meters


# ─────────────────────────────────────────────────────────────────────────────
# HOTEL OWNER DASHBOARD VIEWS
# ─────────────────────────────────────────────────────────────────────────────

from hotel.forms import HotelEditForm, RoomTypeForm, RoomForm
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count


def owner_required(view_func):
    """Decorator: user must own the hotel identified by slug kwarg."""
    from functools import wraps
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        slug = kwargs.get('slug')
        if slug:
            hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
            kwargs['hotel'] = hotel
        return view_func(request, *args, **kwargs)
    return _wrapped


@login_required
def owner_dashboard(request):
    """Owner's main dashboard — lists all their hotels with key stats."""
    hotels = Hotel.objects.filter(user=request.user).order_by('-date')

    hotels_data = []
    total_bookings = 0
    total_revenue = 0

    for hotel in hotels:
        bookings = Booking.objects.filter(hotel=hotel, payment_status='paid')
        revenue = bookings.aggregate(total=Sum('total'))['total'] or 0
        b_count = bookings.count()
        total_bookings += b_count
        total_revenue += revenue
        hotels_data.append({
            'hotel': hotel,
            'booking_count': b_count,
            'total_revenue': revenue,
            'room_count': Room.objects.filter(hotel=hotel).count(),
            'room_type_count': RoomType.objects.filter(hotel=hotel).count(),
        })

    context = {
        'hotels_data': hotels_data,
        'total_hotels': len(hotels_data),
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
    }
    return render(request, 'hotel/owner/dashboard.html', context)


@login_required
def owner_edit_hotel(request, slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)

    if request.method == 'POST':
        form = HotelEditForm(request.POST, request.FILES, instance=hotel)
        if form.is_valid():
            form.save()
            # Re-geocode if address changed
            try:
                from hotel.management.commands.update_coordinates import geocode_address
                lat, lon = geocode_address(hotel.address)
                if lat and lon:
                    hotel.latitude = lat
                    hotel.longitude = lon
                    hotel.save()
            except Exception:
                pass
            messages.success(request, f'"{hotel.name}" updated successfully.')
            return redirect('hotel:owner_dashboard')
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = HotelEditForm(instance=hotel)

    context = {'hotel': hotel, 'form': form}
    return render(request, 'hotel/owner/edit_hotel.html', context)


@login_required
def owner_room_types(request, slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_types = RoomType.objects.filter(hotel=hotel).annotate(
        room_count=Count('room')
    )
    context = {'hotel': hotel, 'room_types': room_types}
    return render(request, 'hotel/owner/room_types.html', context)


@login_required
def owner_add_room_type(request, slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)

    if request.method == 'POST':
        form = RoomTypeForm(request.POST)
        if form.is_valid():
            rt = form.save(commit=False)
            rt.hotel = hotel
            rt.save()
            messages.success(request, f'Room type "{rt.type}" added.')
            return redirect('hotel:owner_room_types', slug=hotel.slug)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = RoomTypeForm()

    context = {'hotel': hotel, 'form': form, 'action': 'Add'}
    return render(request, 'hotel/owner/room_type_form.html', context)


@login_required
def owner_edit_room_type(request, slug, rt_slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)

    if request.method == 'POST':
        form = RoomTypeForm(request.POST, instance=room_type)
        if form.is_valid():
            form.save()
            messages.success(request, f'Room type "{room_type.type}" updated.')
            return redirect('hotel:owner_room_types', slug=hotel.slug)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = RoomTypeForm(instance=room_type)

    context = {'hotel': hotel, 'room_type': room_type, 'form': form, 'action': 'Edit'}
    return render(request, 'hotel/owner/room_type_form.html', context)


@login_required
def owner_delete_room_type(request, slug, rt_slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)
    if request.method == 'POST':
        name = room_type.type
        room_type.delete()
        messages.success(request, f'Room type "{name}" deleted.')
    return redirect('hotel:owner_room_types', slug=hotel.slug)


@login_required
def owner_rooms(request, slug, rt_slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)
    rooms = Room.objects.filter(hotel=hotel, room_type=room_type).order_by('room_number')
    context = {'hotel': hotel, 'room_type': room_type, 'rooms': rooms}
    return render(request, 'hotel/owner/rooms.html', context)


@login_required
def owner_add_room(request, slug, rt_slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)

    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            room = form.save(commit=False)
            room.hotel = hotel
            room.room_type = room_type
            room.is_available = True
            room.save()
            messages.success(request, f'Room {room.room_number} added.')
            return redirect('hotel:owner_rooms', slug=hotel.slug, rt_slug=room_type.slug)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = RoomForm()

    context = {'hotel': hotel, 'room_type': room_type, 'form': form}
    return render(request, 'hotel/owner/room_form.html', context)


@login_required
def owner_delete_room(request, slug, rt_slug, room_id, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    room_type = get_object_or_404(RoomType, hotel=hotel, slug=rt_slug)
    room = get_object_or_404(Room, id=room_id, hotel=hotel, room_type=room_type)
    if request.method == 'POST':
        room_number = room.room_number
        room.delete()
        messages.success(request, f'Room {room_number} deleted.')
    return redirect('hotel:owner_rooms', slug=hotel.slug, rt_slug=room_type.slug)


@login_required
def owner_hotel_bookings(request, slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    bookings = Booking.objects.filter(
        hotel=hotel, payment_status='paid'
    ).order_by('-date').select_related('user', 'room_type')

    total_revenue = bookings.aggregate(total=Sum('total'))['total'] or 0

    context = {
        'hotel': hotel,
        'bookings': bookings,
        'total_revenue': total_revenue,
    }
    return render(request, 'hotel/owner/bookings.html', context)


@login_required
def owner_gallery(request, slug, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    if request.method == 'POST':
        images = request.FILES.getlist('images')
        if images:
            for img in images:
                HotelGallery.objects.create(hotel=hotel, image=img)
            messages.success(request, f'{len(images)} image(s) uploaded.')
        return redirect('hotel:owner_gallery', slug=hotel.slug)
    gallery = HotelGallery.objects.filter(hotel=hotel)
    return render(request, 'hotel/owner/gallery.html', {'hotel': hotel, 'gallery': gallery})


@login_required
def owner_delete_gallery_image(request, slug, img_id, **kwargs):
    hotel = get_object_or_404(Hotel, slug=slug, user=request.user)
    img = get_object_or_404(HotelGallery, id=img_id, hotel=hotel)
    if request.method == 'POST':
        img.delete()
        messages.success(request, 'Image deleted.')
    return redirect('hotel:owner_gallery', slug=hotel.slug)


@csrf_exempt
def contact_hotel(request, slug):
    """Handle the hotel detail page contact form — sends email to hotel."""
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request.'})

    hotel = get_object_or_404(Hotel, slug=slug, status='Live')
    name     = request.POST.get('name', '').strip()
    email    = request.POST.get('email', '').strip()
    phone    = request.POST.get('phone', '').strip()
    message  = request.POST.get('comments', '').strip()

    if not all([name, email, message]):
        return JsonResponse({'status': 'error', 'message': 'Name, email and message are required.'})

    resend_api_key = getattr(settings, 'RESEND_API_KEY', '')
    if resend_api_key:
        try:
            import resend
            resend.api_key = resend_api_key
            resend.Emails.send({
                "from": "HMS Contact <onboarding@resend.dev>",
                "to": [hotel.email],
                "subject": f"New enquiry for {hotel.name} from {name}",
                "text": (
                    f"Name: {name}\n"
                    f"Email: {email}\n"
                    f"Phone: {phone or 'Not provided'}\n\n"
                    f"Message:\n{message}\n\n"
                    f"-- Sent via Hotel Geosmart"
                ),
            })
            return JsonResponse({'status': 'success', 'message': 'Your message has been sent!'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': 'Failed to send message. Please try again.'})
    else:
        # In development without Resend, just acknowledge
        return JsonResponse({'status': 'success', 'message': 'Message received! (Email delivery requires Resend API key.)'})
