def cart_context(request):
    """Context processor to provide the active cart items count to all templates."""
    cart_count = 0
    if hasattr(request, 'user') and request.user.is_authenticated:
        buyer_profile = getattr(request.user, 'buyer_profile', None)
        if buyer_profile:
            try:
                cart = getattr(buyer_profile, 'cart', None)
                if cart:
                    cart_count = sum(item.quantity for item in cart.items.all())
            except Exception:
                cart_count = 0
    return {
        'cart_item_count': cart_count,
    }
