from django import forms
from hotel.models import Hotel, RoomType, Room
from django_ckeditor_5.widgets import CKEditor5Widget


class HotelEditForm(forms.ModelForm):
    class Meta:
        model = Hotel
        fields = ['name', 'description', 'image', 'address', 'mobile', 'email', 'featured']
        widgets = {
            'description': CKEditor5Widget(config_name='extends'),
            'name': forms.TextInput(attrs={'placeholder': 'Hotel name'}),
            'address': forms.TextInput(attrs={'placeholder': 'Full address'}),
            'mobile': forms.TextInput(attrs={'placeholder': 'Phone number'}),
            'email': forms.EmailInput(attrs={'placeholder': 'hotel@example.com'}),
        }


class RoomTypeForm(forms.ModelForm):
    class Meta:
        model = RoomType
        fields = ['type', 'price', 'number_of_beds', 'room_capacity']
        widgets = {
            'type': forms.TextInput(attrs={'placeholder': 'e.g. Standard, Deluxe, Suite'}),
            'price': forms.NumberInput(attrs={'placeholder': 'Price per night (₦)'}),
            'number_of_beds': forms.NumberInput(attrs={'min': 1}),
            'room_capacity': forms.NumberInput(attrs={'min': 1}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Auto-generate slug from type + hotel name
        if not instance.slug:
            import shortuuid
            from django.utils.text import slugify
            base = slugify(instance.type)
            uid = shortuuid.uuid()[:4]
            instance.slug = f"{base}-{uid}"
        if commit:
            instance.save()
        return instance


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['room_number']
        widgets = {
            'room_number': forms.TextInput(attrs={'placeholder': 'e.g. 101, 202, A1'}),
        }
