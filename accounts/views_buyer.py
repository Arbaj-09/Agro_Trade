from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from .decorators import buyer_required
from .models import Buyer
from orders.models import Order, OrderItem

@buyer_required
def buyer_dashboard(request):
    buyer = request.user.buyer_profile
    
    # Order statistics
    orders = Order.objects.filter(buyer=buyer)
    total_orders = orders.count()
    pending_orders = orders.filter(order_status='pending').count()
    delivered_orders = orders.filter(order_status='delivered').count()
    
    # Total spending
    total_spending = orders.filter(order_status='delivered').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    # Recent orders
    recent_orders = orders.select_related().order_by('-created_at')[:5]
    
    context = {
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'total_spending': total_spending,
        'recent_orders': recent_orders,
    }
    
    return render(request, 'buyer/dashboard.html', context)

@buyer_required
def buyer_orders(request):
    buyer = request.user.buyer_profile
    orders = Order.objects.filter(buyer=buyer).prefetch_related('items__farmer', 'items__farmer__user')
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(order_status=status_filter)
    
    context = {
        'orders': orders,
        'status_filter': status_filter,
    }
    
    return render(request, 'buyer/orders.html', context)

@buyer_required
def buyer_order_detail(request, order_id):
    buyer = request.user.buyer_profile
    order = get_object_or_404(Order, id=order_id, buyer=buyer)
    order_items = order.items.select_related('product', 'farmer', 'farmer__user')
    
    context = {
        'order': order,
        'order_items': order_items,
    }
    
    return render(request, 'buyer/order_detail.html', context)

@buyer_required
def buyer_profile(request):
    buyer = request.user.buyer_profile
    
    if request.method == 'POST':
        buyer.full_name = request.POST.get('full_name', buyer.full_name)
        buyer.phone = request.POST.get('phone', buyer.phone)
        buyer.address = request.POST.get('address', buyer.address)
        buyer.city = request.POST.get('city', buyer.city)
        buyer.state = request.POST.get('state', buyer.state)
        buyer.pincode = request.POST.get('pincode', buyer.pincode)
        buyer.save()
        messages.success(request, 'Profile updated successfully')
        return redirect('buyer_profile')
    
    return render(request, 'buyer/profile.html', {'buyer': buyer})
