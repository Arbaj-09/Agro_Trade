from django import forms
from django.conf import settings
import joblib
import json
from pathlib import Path


class PricePredictionForm(forms.Form):
    """Form for crop price prediction using trained ML model"""

    # Load model metadata to get available options
    metadata_path = settings.BASE_DIR / 'ml' / 'models' / 'model_metadata.json'
    if metadata_path.exists():
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        AVAILABLE_CROPS = metadata.get('encoders', {}).get('Crop', [])
        AVAILABLE_STATES = metadata.get('encoders', {}).get('State Name', [])
    else:
        # Fallback options if model not trained
        AVAILABLE_CROPS = ['Wheat', 'Rice', 'Maize', 'Soyabean']
        AVAILABLE_STATES = ['Maharashtra', 'Punjab', 'Haryana', 'Uttar Pradesh', 'Madhya Pradesh']

    MONTH_CHOICES = [(i, i) for i in range(1, 13)]
    YEAR_CHOICES = [(y, y) for y in range(2024, 2028)]

    crop = forms.ChoiceField(
        choices=[(c, c) for c in AVAILABLE_CROPS],
        label='Crop / Commodity',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    state = forms.ChoiceField(
        choices=[(s, s) for s in AVAILABLE_STATES],
        label='State',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    month = forms.IntegerField(
        label='Month',
        min_value=1,
        max_value=12,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 12})
    )

    year = forms.IntegerField(
        label='Year',
        min_value=2008,
        max_value=2030,
        initial=2026,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 2008, 'max': 2030})
    )
