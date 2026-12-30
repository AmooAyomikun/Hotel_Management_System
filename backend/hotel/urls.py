from django.urls import path,include 

from hotel import views

app_name = "hotel"

urlpatterns = [
    path("", views.index, name="index"),
    path("detail/<slug:slug>/", views.hotel_detail, name="hotel_detail"),
    path("detail/<slug:slug>/room-type/<slug:rt_slug>/", views.room_type_detail, name="room_type_detail"),
    path("selected_rooms/", views.selected_rooms, name="selected_rooms"),
    path("checkout/<booking_id>/", views.checkout, name="checkout"),
    path("update_room_status/", views.update_room_status, name="update_room_status"),
    path("hotelier_add_hotel/", views.hotelier_add_hotel, name="hotelier_add_hotel"),
    path('search-hotels/', views.search_hotels_view, name='hotel_hotels'),
    path('hotel-submitted/<slug:slug>/', views.hotel_submitted, name='hotel_submitted'),

    # Payment Routes
    path('api/create_checkout_session/<booking_id>/', views.create_checkout_session, name='api_checkout_session'),
    path('success/<str:booking_id>/', views.payment_success, name='success'),
    path('failed/<booking_id>/', views.payment_failed, name='failed'),

    # Hotel Owner Dashboard
    path('owner/dashboard/', views.owner_dashboard, name='owner_dashboard'),
    path('owner/hotel/<slug:slug>/edit/', views.owner_edit_hotel, name='owner_edit_hotel'),
    path('owner/hotel/<slug:slug>/room-types/', views.owner_room_types, name='owner_room_types'),
    path('owner/hotel/<slug:slug>/room-type/add/', views.owner_add_room_type, name='owner_add_room_type'),
    path('owner/hotel/<slug:slug>/room-type/<slug:rt_slug>/edit/', views.owner_edit_room_type, name='owner_edit_room_type'),
    path('owner/hotel/<slug:slug>/room-type/<slug:rt_slug>/delete/', views.owner_delete_room_type, name='owner_delete_room_type'),
    path('owner/hotel/<slug:slug>/room-type/<slug:rt_slug>/rooms/', views.owner_rooms, name='owner_rooms'),
    path('owner/hotel/<slug:slug>/room-type/<slug:rt_slug>/room/add/', views.owner_add_room, name='owner_add_room'),
    path('owner/hotel/<slug:slug>/room-type/<slug:rt_slug>/room/<int:room_id>/delete/', views.owner_delete_room, name='owner_delete_room'),
    path('owner/hotel/<slug:slug>/bookings/', views.owner_hotel_bookings, name='owner_hotel_bookings'),
    path('owner/hotel/<slug:slug>/gallery/', views.owner_gallery, name='owner_gallery'),
    path('owner/hotel/<slug:slug>/gallery/delete/<int:img_id>/', views.owner_delete_gallery_image, name='owner_delete_gallery_image'),
    path('contact-hotel/<slug:slug>/', views.contact_hotel, name='contact_hotel'),
]