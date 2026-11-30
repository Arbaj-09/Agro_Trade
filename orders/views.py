from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib import messages
from .models import Order, OrderItem, OrderStatus, PaymentStatus, PaymentMethod
from cart.models import Cart, CartItem
from accounts.models import Buyer
from products.models import Product

@login_required
def checkout(request):
    if not hasattr(request.user, 'buyer_profile'):
        messages.error(request, "Please register as a buyer to checkout")
        return redirect('register')
    
    buyer = request.user.buyer_profile
    cart = get_object_or_404(Cart, buyer=buyer)
    cart_items = cart.items.all()
    
    if not cart_items:
        messages.warning(request, "Your cart is empty")
        return redirect('cart')
    
    total_amount = cart.total_price()
    
    if request.method == "POST":
        try:
            with transaction.atomic():
                # Validate stock and active status before creating order
                for cart_item in cart_items:
                    if not cart_item.product.is_active:
                        messages.error(request, f"Product {cart_item.product.name} is not available")
                        return redirect('cart')
                    if cart_item.quantity > cart_item.product.stock:
                        messages.error(request, f"Insufficient stock for {cart_item.product.name}")
                        return redirect('cart')
                
                # Create order
                order = Order.objects.create(
                    buyer=buyer,
                    customer_name=request.POST.get('customer_name', buyer.full_name),
                    phone=request.POST.get('phone', buyer.phone),
                    delivery_address=request.POST.get('delivery_address', buyer.address),
                    city=request.POST.get('city', buyer.city),
                    state=request.POST.get('state', buyer.state),
                    pincode=request.POST.get('pincode', buyer.pincode),
                    total_amount=total_amount,
                    order_status='pending',
                    payment_method='cod',
                    payment_status='pending'
                )
                
                # Create order items and reduce stock
                for cart_item in cart_items:
                    # Get fresh product from database
                    product = Product.objects.select_for_update().get(id=cart_item.product.id)

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        farmer=product.farmer,
                        quantity=cart_item.quantity,
                        unit_price=product.price
                    )

                    # Reduce stock
                    product.stock -= cart_item.quantity
                    product.save()
                
                # Clear cart
                cart_items.delete()
                
                messages.success(request, 'Order placed successfully.')
                return redirect('buyer_orders')
                
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Checkout error: {str(e)}", exc_info=True)
            messages.error(request, "An error occurred while placing your order. Please try again.")
            return redirect('cart')
    
    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total_amount': total_amount,
        'buyer': buyer
    })