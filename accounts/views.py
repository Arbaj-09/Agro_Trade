from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from products.models import Product
from .models import Farmer, Buyer, ContactMessage
from .forms import FarmerRegistrationForm, BuyerRegistrationForm, ContactForm


def home(request):
    featured_products = Product.objects.filter(is_active=True).select_related('farmer')[:6]

    return render(request, 'index.html', {
        'featured_products': featured_products
    })

def about(request):
    return render(request, 'about.html')

def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            return render(request, 'contact.html', {'success': True})
    else:
        form = ContactForm()
    return render(request, 'contact.html', {'form': form})

def login(request):
    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(
            username=email,
            password=password
        )

        if user is not None:
            auth_login(request, user)
            messages.success(request, 'Login successful. Welcome back!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid email or password.')
            return render(request, 'login.html')

    return render(request, 'login.html')

def logout_user(request):
    logout(request)
    return redirect('login')

def register(request):
    # Initialize forms for both GET and POST
    farmer_form = FarmerRegistrationForm()
    buyer_form = BuyerRegistrationForm()
    error_message = None
    
    if request.method == "POST":
        user_type = request.POST.get('user_type')
        
        if user_type == 'farmer':
            farmer_form = FarmerRegistrationForm(request.POST)
            if farmer_form.is_valid():
                farmer_form.save()
                messages.success(request, 'Account created successfully. Please login.')
                return redirect('login')
        elif user_type == 'buyer':
            buyer_form = BuyerRegistrationForm(request.POST)
            if buyer_form.is_valid():
                buyer_form.save()
                messages.success(request, 'Account created successfully. Please login.')
                return redirect('login')
        else:
            error_message = 'Please select a user type'
    
    return render(request, 'register.html', {
        'farmer_form': farmer_form,
        'buyer_form': buyer_form,
        'error': error_message
    })

@login_required
def dashboard(request):
    if hasattr(request.user, 'farmer_profile'):
        return redirect('farmer_dashboard')
    elif hasattr(request.user, 'buyer_profile'):
        return redirect('buyer_dashboard')
    else:
        return redirect('home')

def products(request):
    return render(request, 'products.html')

def product_details(request):
    return render(request, 'product_details.html')



