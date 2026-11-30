from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from .decorators import farmer_required
from .models import Farmer
from products.models import Product, Category
from products.forms import ProductForm
from orders.models import OrderItem, Order
from ml.services.current_market import CurrentMarketService
from ml.services.historical_analysis import HistoricalAnalysisService
from ml.services.forecasting import ForecastingService

@farmer_required
def farmer_dashboard(request):
    farmer = request.user.farmer_profile
    
    # Dashboard statistics
    total_products = Product.objects.filter(farmer=farmer).count()
    active_products = Product.objects.filter(farmer=farmer, is_active=True).count()
    total_stock = Product.objects.filter(farmer=farmer).aggregate(Sum('stock'))['stock__sum'] or 0
    
    # Order statistics
    order_items = OrderItem.objects.filter(farmer=farmer)
    total_orders = order_items.count()
    pending_orders = order_items.filter(order__order_status='pending').count()
    confirmed_orders = order_items.filter(order__order_status='confirmed').count()
    processing_orders = order_items.filter(order__order_status='processing').count()
    shipped_orders = order_items.filter(order__order_status='shipped').count()
    delivered_orders = order_items.filter(order__order_status='delivered').count()
    cancelled_orders = order_items.filter(order__order_status='cancelled').count()
    
    # Revenue calculation
    completed_order_items = order_items.filter(order__order_status='delivered')
    total_revenue = completed_order_items.aggregate(Sum('subtotal'))['subtotal__sum'] or 0
    
    # Monthly revenue (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    monthly_revenue = order_items.filter(
        order__order_status='delivered',
        created_at__gte=thirty_days_ago
    ).aggregate(Sum('subtotal'))['subtotal__sum'] or 0
    
    # Monthly revenue for chart (last 6 months)
    monthly_revenue_chart = []
    for i in range(6):
        month_start = timezone.now() - timedelta(days=30*(i+1))
        month_end = timezone.now() - timedelta(days=30*i)
        month_revenue = order_items.filter(
            order__order_status='delivered',
            created_at__gte=month_start,
            created_at__lt=month_end
        ).aggregate(Sum('subtotal'))['subtotal__sum'] or 0
        monthly_revenue_chart.append({
            'month': month_start.strftime('%b %Y'),
            'revenue': float(month_revenue)
        })
    monthly_revenue_chart.reverse()
    
    # Recent orders
    recent_orders = order_items.select_related('order', 'product').order_by('-created_at')[:10]
    
    # Recent products
    recent_products = Product.objects.filter(farmer=farmer).order_by('-created_at')[:5]
    
    # Low stock products
    low_stock_products = Product.objects.filter(
        farmer=farmer,
        stock__lte=10,
        is_active=True
    )[:5]
    
    # ML Services
    current_market_service = CurrentMarketService()
    historical_service = HistoricalAnalysisService()
    forecast_service = ForecastingService()
    
    # Current market status
    current_market_available = current_market_service.is_api_key_configured()
    current_market_data = None
    current_market_total = None
    if current_market_available:
        cached_data = current_market_service.get_cached_data()
        if cached_data and cached_data.get('success'):
            records = cached_data.get('records', [])
            current_market_data = records[:5]
            current_market_total = len(records)
    
    # Historical data
    historical_available = historical_service.df is not None
    historical_date_range = historical_service.get_date_range()
    
    # Forecast availability
    forecast_available = forecast_service.is_available()
    forecast_info = forecast_service.get_model_info() if forecast_available else None
    
    # Get farmer's crops for market intelligence
    farmer_crops = Product.objects.filter(
        farmer=farmer,
        is_active=True
    ).values_list('name', flat=True).distinct()[:5]
    
    context = {
        'total_products': total_products,
        'active_products': active_products,
        'total_stock': total_stock,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'confirmed_orders': confirmed_orders,
        'processing_orders': processing_orders,
        'shipped_orders': shipped_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'monthly_revenue_chart': monthly_revenue_chart,
        'recent_orders': recent_orders,
        'recent_products': recent_products,
        'low_stock_products': low_stock_products,
        'current_market_available': current_market_available,
        'current_market_data': current_market_data,
        'current_market_total': current_market_total,
        'historical_available': historical_available,
        'historical_date_range': historical_date_range,
        'forecast_available': forecast_available,
        'forecast_info': forecast_info,
        'farmer_crops': list(farmer_crops),
    }
    
    return render(request, 'farmer/dashboard.html', context)

@farmer_required
def farmer_products(request):
    farmer = request.user.farmer_profile
    products = Product.objects.filter(farmer=farmer).select_related('category_fk')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        products = products.filter(category_fk_id=category_filter)
    
    context = {
        'products': products,
        'search_query': search_query,
        'category_filter': category_filter,
    }
    
    return render(request, 'farmer/products.html', context)

@farmer_required
def farmer_orders(request):
    farmer = request.user.farmer_profile
    order_items = OrderItem.objects.filter(farmer=farmer).select_related('order', 'product', 'order__buyer')
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        order_items = order_items.filter(order__order_status=status_filter)
    
    context = {
        'order_items': order_items,
        'status_filter': status_filter,
    }
    
    return render(request, 'farmer/orders.html', context)

@farmer_required
def farmer_reports(request):
    farmer = request.user.farmer_profile
    
    # Monthly revenue
    thirty_days_ago = timezone.now() - timedelta(days=30)
    monthly_revenue = OrderItem.objects.filter(
        farmer=farmer,
        order__order_status='DELIVERED',
        created_at__gte=thirty_days_ago
    ).aggregate(Sum('subtotal'))['subtotal__sum'] or 0
    
    # Top selling products
    top_products = OrderItem.objects.filter(
        farmer=farmer,
        order__order_status='DELIVERED'
    ).values('product__name').annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('subtotal')
    ).order_by('-total_sold')[:10]
    
    # Inventory summary
    low_stock_products = Product.objects.filter(
        farmer=farmer,
        stock__lte=10,
        is_active=True
    )
    
    context = {
        'monthly_revenue': monthly_revenue,
        'top_products': top_products,
        'low_stock_products': low_stock_products,
    }

    return render(request, 'farmer/reports.html', context)

@farmer_required
def farmer_product_add(request):
    farmer = request.user.farmer_profile

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.farmer = farmer
            product.save()
            messages.success(request, f'{product.name} added successfully')
            return redirect('farmer_products')
        else:
            messages.error(request, 'Please correct the errors below')
    else:
        form = ProductForm()

    categories = Category.objects.all()
    return render(request, 'farmer/product_form.html', {
        'form': form,
        'categories': categories,
        'action': 'Add'
    })

@farmer_required
def farmer_product_edit(request, product_id):
    farmer = request.user.farmer_profile
    product = get_object_or_404(Product, id=product_id, farmer=farmer)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'{product.name} updated successfully')
            return redirect('farmer_products')
        else:
            messages.error(request, 'Please correct the errors below')
    else:
        form = ProductForm(instance=product)

    categories = Category.objects.all()
    return render(request, 'farmer/product_form.html', {
        'form': form,
        'product': product,
        'categories': categories,
        'action': 'Edit'
    })

@farmer_required
def farmer_product_delete(request, product_id):
    farmer = request.user.farmer_profile
    product = get_object_or_404(Product, id=product_id, farmer=farmer)

    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'{product_name} deleted successfully')
        return redirect('farmer_products')

    return render(request, 'farmer/product_delete.html', {'product': product})

@farmer_required
def farmer_order_update(request, order_item_id):
    farmer = request.user.farmer_profile
    order_item = get_object_or_404(OrderItem, id=order_item_id, farmer=farmer)

    if request.method == 'POST':
        new_status = request.POST.get('order_status')
        valid_statuses = ['confirmed', 'processing', 'shipped', 'delivered', 'cancelled']

        if new_status in valid_statuses:
            order_item.order.order_status = new_status
            order_item.order.save()
            messages.success(request, f'Order status updated to {new_status}')
        else:
            messages.error(request, 'Invalid status')

        return redirect('farmer_orders')

    return render(request, 'farmer/order_update.html', {
        'order_item': order_item,
        'valid_statuses': valid_statuses
    })

@farmer_required
def farmer_order_detail(request, order_item_id):
    farmer = request.user.farmer_profile
    order_item = get_object_or_404(
        OrderItem.objects.select_related('order__buyer', 'order__buyer__user'),
        id=order_item_id,
        farmer=farmer
    )
    order = order_item.order
    
    # Get all order items for this order (other farmers' items)
    all_order_items = order.items.all().select_related('product', 'farmer')
    
    context = {
        'order': order,
        'order_item': order_item,
        'all_order_items': all_order_items,
    }
    
    return render(request, 'farmer/order_detail.html', context)
