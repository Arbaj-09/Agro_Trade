from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count, Avg, Q
from django.conf import settings
from accounts.models import Farmer, Buyer, ContactMessage
from products.models import Product, Category
from orders.models import Order, OrderItem

@staff_member_required
def admin_dashboard(request):
    # User statistics
    total_users = Farmer.objects.count() + Buyer.objects.count()
    total_farmers = Farmer.objects.count()
    total_buyers = Buyer.objects.count()
    
    # Product statistics
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    low_stock_products = Product.objects.filter(stock__lte=10, is_active=True).count()
    total_categories = Category.objects.count()
    
    # Order statistics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(order_status='pending').count()
    delivered_orders = Order.objects.filter(order_status='delivered').count()
    cancelled_orders = Order.objects.filter(order_status='cancelled').count()
    
    # Sales statistics
    total_sales = Order.objects.filter(order_status='delivered').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    # Recent orders
    recent_orders = Order.objects.select_related('buyer').order_by('-created_at')[:10]
    
    # Category performance
    category_stats = Product.objects.values('category_fk__name').annotate(
        product_count=Count('id'),
        total_stock=Sum('stock')
    ).order_by('-product_count')[:10]
    
    # Unread contact messages
    from accounts.models import ContactMessage
    unread_messages = ContactMessage.objects.filter(is_read=False).count()
    
    context = {
        'total_users': total_users,
        'total_farmers': total_farmers,
        'total_buyers': total_buyers,
        'total_products': total_products,
        'active_products': active_products,
        'low_stock_products': low_stock_products,
        'total_categories': total_categories,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'total_sales': total_sales,
        'recent_orders': recent_orders,
        'category_stats': category_stats,
        'unread_messages': unread_messages,
    }
    
    return render(request, 'admin_dashboard/dashboard.html', context)


# ==================== FARMER MANAGEMENT ====================

@staff_member_required
def admin_farmers(request):
    """List all farmers with search and filters"""
    farmers = Farmer.objects.select_related('user').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        farmers = farmers.filter(
            Q(full_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Filter by approval status
    approval_filter = request.GET.get('approval', '')
    if approval_filter:
        if approval_filter == 'approved':
            farmers = farmers.filter(is_approved=True)
        elif approval_filter == 'pending':
            farmers = farmers.filter(is_approved=False)
    
    context = {
        'farmers': farmers,
        'search_query': search_query,
        'approval_filter': approval_filter,
    }
    
    return render(request, 'admin_dashboard/farmers.html', context)


@staff_member_required
def admin_farmer_detail(request, farmer_id):
    """Farmer detail with statistics"""
    farmer = get_object_or_404(Farmer, id=farmer_id)
    
    # Statistics
    total_products = Product.objects.filter(farmer=farmer).count()
    active_products = Product.objects.filter(farmer=farmer, is_active=True).count()
    low_stock_products = Product.objects.filter(farmer=farmer, stock__lte=10, is_active=True).count()
    
    order_items = OrderItem.objects.filter(farmer=farmer)
    total_orders = order_items.count()
    pending_orders = order_items.filter(order__order_status='pending').count()
    delivered_orders = order_items.filter(order__order_status='delivered').count()
    
    revenue = order_items.filter(order__order_status='delivered').aggregate(
        Sum('subtotal')
    )['subtotal__sum'] or 0
    
    context = {
        'farmer': farmer,
        'total_products': total_products,
        'active_products': active_products,
        'low_stock_products': low_stock_products,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'revenue': revenue,
    }
    
    return render(request, 'admin_dashboard/farmer_detail.html', context)


@staff_member_required
def admin_farmer_edit(request, farmer_id):
    """Edit farmer profile"""
    farmer = get_object_or_404(Farmer, id=farmer_id)
    
    if request.method == 'POST':
        farmer.full_name = request.POST.get('full_name', farmer.full_name)
        farmer.phone = request.POST.get('phone', farmer.phone)
        farmer.address = request.POST.get('address', farmer.address)
        farmer.city = request.POST.get('city', farmer.city)
        farmer.state = request.POST.get('state', farmer.state)
        farmer.pincode = request.POST.get('pincode', farmer.pincode)
        farmer.is_approved = request.POST.get('is_approved') == 'on'
        farmer.save()
        
        messages.success(request, 'Farmer profile updated successfully')
        return redirect('admin_farmer_detail', farmer_id=farmer.id)
    
    return render(request, 'admin_dashboard/farmer_edit.html', {'farmer': farmer})


@staff_member_required
def admin_farmer_reset_password(request, farmer_id):
    """Reset farmer password"""
    farmer = get_object_or_404(Farmer, id=farmer_id)
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return redirect('admin_farmer_detail', farmer_id=farmer.id)
        
        if len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters')
            return redirect('admin_farmer_detail', farmer_id=farmer.id)
        
        farmer.user.set_password(new_password)
        farmer.user.save()
        
        messages.success(request, 'Password reset successfully')
        return redirect('admin_farmer_detail', farmer_id=farmer.id)
    
    return render(request, 'admin_dashboard/farmer_reset_password.html', {'farmer': farmer})


@staff_member_required
def admin_farmer_toggle_approval(request, farmer_id):
    """Toggle farmer approval status"""
    farmer = get_object_or_404(Farmer, id=farmer_id)
    farmer.is_approved = not farmer.is_approved
    farmer.save()
    
    status = 'approved' if farmer.is_approved else 'disapproved'
    messages.success(request, f'Farmer {status} successfully')
    return redirect('admin_farmers')


# ==================== BUYER MANAGEMENT ====================

@staff_member_required
def admin_buyers(request):
    """List all buyers with search and filters"""
    buyers = Buyer.objects.select_related('user').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        buyers = buyers.filter(
            Q(full_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    context = {
        'buyers': buyers,
        'search_query': search_query,
    }
    
    return render(request, 'admin_dashboard/buyers.html', context)


@staff_member_required
def admin_buyer_detail(request, buyer_id):
    """Buyer detail with statistics"""
    buyer = get_object_or_404(Buyer, id=buyer_id)
    
    # Statistics
    orders = Order.objects.filter(buyer=buyer)
    total_orders = orders.count()
    pending_orders = orders.filter(order_status='pending').count()
    delivered_orders = orders.filter(order_status='delivered').count()
    
    total_spending = orders.filter(order_status='delivered').aggregate(
        Sum('total_amount')
    )['total_amount__sum'] or 0
    
    context = {
        'buyer': buyer,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'total_spending': total_spending,
    }
    
    return render(request, 'admin_dashboard/buyer_detail.html', context)


@staff_member_required
def admin_buyer_edit(request, buyer_id):
    """Edit buyer profile"""
    buyer = get_object_or_404(Buyer, id=buyer_id)
    
    if request.method == 'POST':
        buyer.full_name = request.POST.get('full_name', buyer.full_name)
        buyer.phone = request.POST.get('phone', buyer.phone)
        buyer.address = request.POST.get('address', buyer.address)
        buyer.city = request.POST.get('city', buyer.city)
        buyer.state = request.POST.get('state', buyer.state)
        buyer.pincode = request.POST.get('pincode', buyer.pincode)
        buyer.save()
        
        messages.success(request, 'Buyer profile updated successfully')
        return redirect('admin_buyer_detail', buyer_id=buyer.id)
    
    return render(request, 'admin_dashboard/buyer_edit.html', {'buyer': buyer})


@staff_member_required
def admin_buyer_reset_password(request, buyer_id):
    """Reset buyer password"""
    buyer = get_object_or_404(Buyer, id=buyer_id)
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return redirect('admin_buyer_detail', buyer_id=buyer.id)
        
        if len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters')
            return redirect('admin_buyer_detail', buyer_id=buyer.id)
        
        buyer.user.set_password(new_password)
        buyer.user.save()
        
        messages.success(request, 'Password reset successfully')
        return redirect('admin_buyer_detail', buyer_id=buyer.id)
    
    return render(request, 'admin_dashboard/buyer_reset_password.html', {'buyer': buyer})


# ==================== PRODUCT MANAGEMENT ====================

@staff_member_required
def admin_products(request):
    """List all products with search and filters"""
    products = Product.objects.select_related('farmer', 'category_fk').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Filter by farmer
    farmer_filter = request.GET.get('farmer', '')
    if farmer_filter:
        products = products.filter(farmer_id=farmer_filter)
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        products = products.filter(category_fk_id=category_filter)
    
    # Filter by active status
    active_filter = request.GET.get('active', '')
    if active_filter:
        if active_filter == 'active':
            products = products.filter(is_active=True)
        elif active_filter == 'inactive':
            products = products.filter(is_active=False)
    
    # Low stock filter
    low_stock = request.GET.get('low_stock', '')
    if low_stock:
        products = products.filter(stock__lte=10)
    
    context = {
        'products': products,
        'search_query': search_query,
        'farmer_filter': farmer_filter,
        'category_filter': category_filter,
        'active_filter': active_filter,
        'farmers': Farmer.objects.all(),
        'categories': Category.objects.all(),
    }
    
    return render(request, 'admin_dashboard/products.html', context)


@staff_member_required
def admin_product_detail(request, product_id):
    """Product detail"""
    product = get_object_or_404(Product, id=product_id)
    
    # Get order items for this product
    order_items = OrderItem.objects.filter(product=product)
    total_orders = order_items.count()
    total_sold = order_items.aggregate(Sum('quantity'))['quantity__sum'] or 0
    
    context = {
        'product': product,
        'total_orders': total_orders,
        'total_sold': total_sold,
    }
    
    return render(request, 'admin_dashboard/product_detail.html', context)


@staff_member_required
def admin_product_toggle_active(request, product_id):
    """Toggle product active status"""
    product = get_object_or_404(Product, id=product_id)
    product.is_active = not product.is_active
    product.save()
    
    status = 'activated' if product.is_active else 'deactivated'
    messages.success(request, f'Product {status} successfully')
    return redirect('admin_products')


# ==================== CATEGORY MANAGEMENT ====================

@staff_member_required
def admin_categories(request):
    """List all categories"""
    categories = Category.objects.all()
    
    context = {
        'categories': categories,
    }
    
    return render(request, 'admin_dashboard/categories.html', context)


# ==================== ORDER MANAGEMENT ====================

@staff_member_required
def admin_orders(request):
    """List all orders with search and filters"""
    orders = Order.objects.select_related('buyer').prefetch_related('items').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(customer_name__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(order_status=status_filter)
    
    context = {
        'orders': orders,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'admin_dashboard/orders.html', context)


@staff_member_required
def admin_order_detail(request, order_id):
    """Order detail with buyer and farmer information"""
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.select_related('product', 'farmer')
    
    context = {
        'order': order,
        'order_items': order_items,
    }
    
    return render(request, 'admin_dashboard/order_detail.html', context)


# ==================== CONTACT MESSAGES ====================

@staff_member_required
def admin_contact_messages(request):
    """List all contact messages"""
    messages_list = ContactMessage.objects.all().order_by('-created_at')
    
    # Mark as read
    if request.GET.get('mark_read'):
        messages_list.update(is_read=True)
        messages.success(request, 'All messages marked as read')
        return redirect('admin_contact_messages')
    
    context = {
        'messages': messages_list,
    }
    
    return render(request, 'admin_dashboard/contact_messages.html', context)


@staff_member_required
def admin_contact_message_detail(request, message_id):
    """Contact message detail"""
    message = get_object_or_404(ContactMessage, id=message_id)
    
    # Mark as read
    if not message.is_read:
        message.is_read = True
        message.save()
    
    return render(request, 'admin_dashboard/contact_message_detail.html', {'message': message})


# ==================== ADMIN PROFILE ====================

@staff_member_required
def admin_profile(request):
    """Admin profile"""
    user = request.user
    
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        
        messages.success(request, 'Profile updated successfully')
        return redirect('admin_profile')
    
    return render(request, 'admin_dashboard/admin_profile.html', {'user': user})


# ==================== ML & MARKET INTELLIGENCE ====================

@staff_member_required
def admin_dataset(request):
    """Dataset management page"""
    from ml.services.historical_analysis import HistoricalAnalysisService
    
    service = HistoricalAnalysisService()
    
    dataset_info = {
        'file_exists': service.dataset_path.exists(),
        'date_range': service.get_date_range(),
        'available_crops': service.get_available_crops(),
        'available_states': service.get_available_states(),
        'available_markets': service.get_available_markets(),
    }
    
    if service.df is not None:
        dataset_info['total_records'] = len(service.df)
        dataset_info['columns'] = list(service.df.columns)
    
    context = {
        'dataset_info': dataset_info,
    }
    
    return render(request, 'admin_dashboard/dataset.html', context)


@staff_member_required
def admin_model_training(request):
    """Model training UI"""
    from ml.services.forecasting import ForecastingService
    
    service = ForecastingService()
    model_info = service.get_model_info()
    
    context = {
        'model_available': service.is_available(),
        'model_info': model_info,
    }
    
    return render(request, 'admin_dashboard/model_training.html', context)


@staff_member_required
def admin_model_metrics(request):
    """Model metrics dashboard"""
    from ml.services.forecasting import ForecastingService
    import json
    from pathlib import Path
    
    service = ForecastingService()
    model_info = service.get_model_info()
    
    # Load audit file
    audit_path = Path(settings.BASE_DIR) / 'ml' / 'models' / 'forecasting_audit.json'
    audit_info = None
    if audit_path.exists():
        with open(audit_path, 'r') as f:
            audit_info = json.load(f)
    
    context = {
        'model_available': service.is_available(),
        'model_info': model_info,
        'audit_info': audit_info,
    }
    
    return render(request, 'admin_dashboard/model_metrics.html', context)


# ==================== REPORTS ====================

@staff_member_required
def admin_sales_report(request):
    """Sales report"""
    from datetime import datetime, timedelta
    
    # Default to last 30 days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    if request.GET.get('start_date'):
        start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d')
    if request.GET.get('end_date'):
        end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d')
    
    orders = Order.objects.filter(
        created_at__range=[start_date, end_date]
    )
    
    total_orders = orders.count()
    delivered_orders = orders.filter(order_status='delivered').count()
    cancelled_orders = orders.filter(order_status='cancelled').count()
    total_revenue = orders.filter(order_status='delivered').aggregate(
        Sum('total_amount')
    )['total_amount__sum'] or 0
    
    # Monthly revenue
    monthly_revenue = orders.filter(order_status='delivered').extra(
        select={'month': 'strftime("%%Y-%%m", created_at)'}
    ).values('month').annotate(
        revenue=Sum('total_amount')
    ).order_by('month')
    
    context = {
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
        'total_orders': total_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
    }
    
    return render(request, 'admin_dashboard/sales_report.html', context)


@staff_member_required
def admin_farmer_report(request):
    """Farmer report"""
    farmers = Farmer.objects.all()
    
    farmer_stats = []
    for farmer in farmers:
        products = Product.objects.filter(farmer=farmer)
        order_items = OrderItem.objects.filter(farmer=farmer)
        
        farmer_stats.append({
            'farmer': farmer,
            'total_products': products.count(),
            'active_products': products.filter(is_active=True).count(),
            'total_orders': order_items.count(),
            'revenue': order_items.filter(order__order_status='delivered').aggregate(
                Sum('subtotal')
            )['subtotal__sum'] or 0,
        })
    
    context = {
        'farmer_stats': farmer_stats,
    }
    
    return render(request, 'admin_dashboard/farmer_report.html', context)


@staff_member_required
def admin_product_report(request):
    """Product report"""
    products = Product.objects.select_related('farmer', 'category_fk').all()
    
    product_stats = []
    for product in products:
        order_items = OrderItem.objects.filter(product=product)
        
        product_stats.append({
            'product': product,
            'total_orders': order_items.count(),
            'total_sold': order_items.aggregate(Sum('quantity'))['quantity__sum'] or 0,
            'revenue': order_items.filter(order__order_status='delivered').aggregate(
                Sum('subtotal')
            )['subtotal__sum'] or 0,
        })
    
    context = {
        'product_stats': product_stats,
    }
    
    return render(request, 'admin_dashboard/product_report.html', context)
