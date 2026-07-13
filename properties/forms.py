from django import forms
from .models import Property
from django import forms
from .models import Property

class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = (
            'title',
            'address', 
            'price',
            'distance_to_uni',
            'description',
            'house_rules',
            'main_photo',
        )
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter property title'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter full address'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Monthly price in USD',
                'step': '0.01'
            }),
            'distance_to_uni': forms.NumberInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Distance to campus in km',
                'step': '0.1'
            }),
            'description': forms.Textarea(attrs={
                'rows': 4, 
                'class': 'form-control', 
                'placeholder': 'Describe the property'
            }),
            'house_rules': forms.Textarea(attrs={
                'rows': 2, 
                'class': 'form-control', 
                'placeholder': 'List any house rules'
            }),
            'main_photo': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make price required since it's not nullable in your model
        self.fields['price'].required = True