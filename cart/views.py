from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Cart, CartItem
from products.models import Product
from accounts.models import Buyer

def get_or_create_cart(request):
    if request.user.is_authenticated and hasattr(request.user, 'buyer_profile'):
        cart, created = Cart.objects.get_or_create(buyer=request.user.buyer_profile)
        return cart
    return None

@login_required
def add_to_cart(request, product_id):
    if not hasattr(request.user, 'buyer_profile'):
        messages.error(request, "Please register as a buyer to add items to cart")
        return redirect('register')
    
    buyer = request.user.buyer_profile
    cart, created = Cart.objects.get_or_create(buyer=buyer)
    product = get_object_or_404(Product, id=product_id)
    
    if not product.is_active:
        messages.error(request, "This product is not available")
        return redirect('products')
    
    if product.stock <= 0:
        messages.error(request, "This product is out of stock")
        return redirect('product_details', product_id=product_id)

    try:
        requested_quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, "Enter a valid quantity")
        return redirect('product_details', product_id=product_id)
    if requested_quantity < 1:
        messages.error(request, "Quantity must be at least 1")
        return redirect('product_details', product_id=product_id)
    if requested_quantity > product.stock:
        messages.error(request, f"Only {product.stock} {product.unit} available")
        return redirect('product_details', product_id=product_id)
    
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )
    
    if not created:
        if cart_item.quantity + requested_quantity <= product.stock:
            cart_item.quantity += requested_quantity
            cart_item.save()
            messages.success(request, f"{product.name} quantity updated in cart")
        else:
            messages.warning(request, f"Cannot add more. Only {product.stock} available")
    else:
        cart_item.quantity = requested_quantity
        cart_item.save(update_fields=['quantity'])
        messages.success(request, f"{product.name} added to cart successfully!")

    return redirect('cart')

@login_required
def buy_now(request, product_id):
    if not hasattr(request.user, 'buyer_profile'):
        messages.error(request, "Please register as a buyer to purchase")
        return redirect('register')
    
    buyer = request.user.buyer_profile
    cart, created = Cart.objects.get_or_create(buyer=buyer)
    product = get_object_or_404(Product, id=product_id)
    
    if not product.is_active:
        messages.error(request, "This product is not available")
        return redirect('products')
    
    if product.stock <= 0:
        messages.error(request, "This product is out of stock")
        return redirect('product_details', product_id=product_id)
    
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )
    
    if not created:
        if cart_item.quantity < product.stock:
            cart_item.quantity += 1
            cart_item.save()
        else:
            messages.warning(request, f"Cannot add more. Only {product.stock} available")

    return redirect('checkout')

@login_required
def cart(request):
    if not hasattr(request.user, 'buyer_profile'):
        messages.error(request, "Please register as a buyer to view cart")
        return redirect('register')
    
    buyer = request.user.buyer_profile
    cart = get_object_or_404(Cart, buyer=buyer)
    cart_items = cart.items.all()
    
    grand_total = cart.total_price()

    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'grand_total': grand_total,
    })

@login_required
def increase_quantity(request, cart_item_id):
    if not hasattr(request.user, 'buyer_profile'):
        return redirect('cart')
    
    buyer = request.user.buyer_profile
    cart = get_object_or_404(Cart, buyer=buyer)
    cart_item = get_object_or_404(CartItem, id=cart_item_id, cart=cart)
    
    if cart_item.quantity < cart_item.product.stock:
        cart_item.quantity += 1
        cart_item.save()
    else:
        messages.warning(request, f"Cannot add more. Only {cart_item.product.stock} available")

    return redirect('cart')

@login_required
def decrease_quantity(request, cart_item_id):
    if not hasattr(request.user, 'buyer_profile'):
        return redirect('cart')
    
    buyer = request.user.buyer_profile
    cart = get_object_or_404(Cart, buyer=buyer)
    cart_item = get_object_or_404(CartItem, id=cart_item_id, cart=cart)

    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()

    return redirect('cart')

@login_required
def remove_from_cart(request, cart_item_id):
    if not hasattr(request.user, 'buyer_profile'):
        return redirect('cart')
    
    buyer = request.user.buyer_profile
    cart = get_object_or_404(Cart, buyer=buyer)
    cart_item = get_object_or_404(CartItem, id=cart_item_id, cart=cart)
    cart_item.delete()

    return redirect('cart')
