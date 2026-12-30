from django.core.management.base import BaseCommand
from django.conf import settings
from hotel.models import Hotel
import requests


def geocode_address(address):
    """Geocode an address using Geoapify. Reads API key from settings."""
    api_key = settings.GEOAPIFY_API_KEY
    url = f'https://api.geoapify.com/v1/geocode/search?text={address}&apiKey={api_key}'
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('features'):
            coordinates = data['features'][0]['geometry']['coordinates']
            return coordinates[1], coordinates[0]  # latitude, longitude
    except Exception:
        pass
    return None, None


def update_hotel_coordinates():
    hotels = Hotel.objects.filter(latitude__isnull=True, longitude__isnull=True)
    for hotel in hotels:
        lat, lon = geocode_address(hotel.address)
        if lat and lon:
            hotel.latitude = lat
            hotel.longitude = lon
            hotel.save()
            print(f"Updated {hotel.name}: {lat}, {lon}")
        else:
            print(f"Could not geocode: {hotel.name}")


class Command(BaseCommand):
    help = 'Updates hotels with missing latitude/longitude based on their address'

    def handle(self, *args, **kwargs):
        update_hotel_coordinates()
        self.stdout.write(self.style.SUCCESS('Coordinates update complete.'))
