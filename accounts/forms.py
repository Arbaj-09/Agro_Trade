from django import forms
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.db import transaction
from .models import Farmer, Buyer, ContactMessage

phone_number_validator = RegexValidator(
    regex=r'^[0-9]{10}$',
    message='Enter a 10-digit phone number.',
)

def validate_person_name(value):
    """Allow Unicode letters and common name punctuation, but no digits."""
    allowed_punctuation = " .'-"
    if not value or not any(character.isalpha() for character in value) or any(
        not (character.isalpha() or character in allowed_punctuation)
        for character in value
    ):
        raise forms.ValidationError('Use letters only in this field; spaces, apostrophes, dots, and hyphens are allowed.')
    return value

def validate_postal_code(value):
    if not value or not value.isascii() or not value.isdigit() or len(value) != 6:
        raise forms.ValidationError('Enter a 6-digit pincode.')

def registration_fields():
    """Widget attributes used by the hand-written registration template."""
    return {
        'full_name': forms.TextInput(attrs={'minlength': '2', 'maxlength': '100', 'pattern': "[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'-]*", 'title': 'Use letters only; spaces, apostrophes, dots, and hyphens are allowed.'}),
        'city': forms.TextInput(attrs={'maxlength': '100', 'pattern': "[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'-]*", 'title': 'Enter a city name using letters.'}),
        'state': forms.TextInput(attrs={'maxlength': '100', 'pattern': "[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'-]*", 'title': 'Enter a state name using letters.'}),
        'pincode': forms.TextInput(attrs={'minlength': '6', 'maxlength': '6', 'pattern': '[0-9]{6}', 'inputmode': 'numeric', 'title': 'Enter a 6-digit pincode.'}),
    }

class FarmerRegistrationForm(forms.ModelForm):
    username = forms.EmailField(label='Email')
    password = forms.CharField(min_length=8, widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    phone = forms.CharField(
        max_length=10,
        validators=[phone_number_validator],
        widget=forms.TextInput(attrs={
            'type': 'tel',
            'maxlength': '10',
            'pattern': '[0-9]{10}',
            'inputmode': 'numeric',
        }),
    )

    class Meta:
        model = Farmer
        fields = ['full_name', 'phone', 'address', 'city', 'state', 'pincode']
        widgets = registration_fields()

    def clean_full_name(self):
        return validate_person_name(self.cleaned_data['full_name'])

    def clean_city(self):
        return validate_person_name(self.cleaned_data['city'])

    def clean_state(self):
        return validate_person_name(self.cleaned_data['state'])

    def clean_pincode(self):
        value = self.cleaned_data['pincode']
        validate_postal_code(value)
        return value

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            username = username.strip().lower()
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("A user with this email already exists")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['username'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['full_name']
        )
        farmer = super().save(commit=False)
        farmer.user = user
        if commit:
            farmer.save()
        return farmer

class BuyerRegistrationForm(forms.ModelForm):
    username = forms.EmailField(label='Email')
    password = forms.CharField(min_length=8, widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    phone = forms.CharField(
        max_length=10,
        validators=[phone_number_validator],
        widget=forms.TextInput(attrs={
            'type': 'tel',
            'maxlength': '10',
            'pattern': '[0-9]{10}',
            'inputmode': 'numeric',
        }),
    )

    class Meta:
        model = Buyer
        fields = ['full_name', 'phone', 'address', 'city', 'state', 'pincode']
        widgets = registration_fields()

    def clean_full_name(self):
        return validate_person_name(self.cleaned_data['full_name'])

    def clean_city(self):
        return validate_person_name(self.cleaned_data['city'])

    def clean_state(self):
        return validate_person_name(self.cleaned_data['state'])

    def clean_pincode(self):
        value = self.cleaned_data['pincode']
        validate_postal_code(value)
        return value

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            username = username.strip().lower()
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("A user with this email already exists")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['username'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['full_name']
        )
        buyer = super().save(commit=False)
        buyer.user = user
        if commit:
            buyer.save()
        return buyer

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 5}),
        }
