from django.contrib import admin
from .models import Cart, CartItem

class CartItemInline(admin.TabularInline):
    model = CartItem
    readonly_fields = ['product', 'quantity', 'subtotal']
    extra = 0

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['buyer', 'total_price', 'created_at', 'updated_at']
    list_filter = ['created_at']
    search_fields = ['buyer__full_name', 'buyer__user__email']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [CartItemInline]

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'subtotal', 'created_at']
    list_filter = ['created_at']
    search_fields = ['product__name', 'cart__buyer__full_name']
    readonly_fields = ['created_at', 'subtotal']
