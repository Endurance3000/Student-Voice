from django import forms
from .models import Complaint
from departments.models import Category
from django.core.exceptions import ValidationError
import os

class ComplaintForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_category'}),
        empty_label="-- Select Category --",
    )
    location = forms.ChoiceField(
        choices=Complaint.BUILDING_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_location'}),
        required=True,
        label="Building / Block"
    )

    class Meta:
        model = Complaint
        fields = ['category', 'location', 'title', 'description', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control', 
                'id': 'id_title',
                'placeholder': 'Enter a concise title (max 100 chars)...',
                'maxlength': '100'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control', 
                'id': 'id_description',
                'rows': 5, 
                'placeholder': 'Explain the issue in detail (max 1000 chars)...',
                'maxlength': '1000'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control', 
                'id': 'id_image',
                'accept': '.jpg,.jpeg,.png'
            }),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            # Validate file size (Max: 5 MB)
            max_size = 5 * 1024 * 1024  # 5 Megabytes
            if image.size > max_size:
                raise ValidationError("Image file size exceeds the 5 MB limit.")
            
            # Validate file extension
            ext = os.path.splitext(image.name)[1].lower()
            valid_extensions = ['.jpg', '.jpeg', '.png']
            if ext not in valid_extensions:
                raise ValidationError("Unsupported file extension. Only .jpg, .jpeg, and .png are allowed.")
        return image
