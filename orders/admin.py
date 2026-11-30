from django.contrib import admin
from .models import Order, OrderItem

# Register your models here.

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ['product', 'farmer', 'quantity', 'unit_price', 'subtotal']
    extra = 0
    can_delete = False

def get_farmers(obj):
    farmers = obj.items.values_list('farmer__full_name', flat=True).distinct()
    return ', '.join([f for f in farmers if f]) or 'N/A'
get_farmers.short_description = 'Farmer(s)'

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'buyer_name', get_farmers, 'customer_name', 'total_amount', 'order_status', 'payment_status', 'created_at']
    list_filter = ['order_status', 'payment_status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'customer_name', 'buyer__full_name', 'buyer__user__email', 'phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    list_select_related = ['buyer', 'buyer__user']
    
    def buyer_name(self, obj):
        return obj.buyer.full_name if obj.buyer else obj.customer_name
    buyer_name.short_description = 'Buyer'
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'buyer', 'customer_name', 'phone')
        }),
        ('Delivery Information', {
            'fields': ('delivery_address', 'city', 'state', 'pincode')
        }),
        ('Payment Information', {
            'fields': ('total_amount', 'payment_method', 'payment_status')
        }),
        ('Status', {
            'fields': ('order_status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'product', 'farmer', 'quantity', 'unit_price', 'subtotal', 'created_at']
    list_filter = ['created_at', 'farmer']
    search_fields = ['order__order_number', 'product__name', 'farmer__full_name', 'farmer__user__email']
    readonly_fields = ['created_at', 'subtotal']
    list_select_related = ['order', 'product', 'farmer', 'farmer__user']
    
    def order_number(self, obj):
        return obj.order.order_number
    order_number.short_description = 'Order #'