from django.contrib import admin
from .models import Category, Product

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at']

def farmer_display(obj):
    if obj.farmer:
        return f"{obj.farmer.full_name} | {obj.farmer.user.email} | {obj.farmer.phone} | {obj.farmer.city}"
    return "Unassigned / Legacy Product"
farmer_display.short_description = 'Farmer'

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', farmer_display, 'category_fk', 'price', 'stock', 'is_active', 'created_at']
    list_filter = ['is_active', 'category_fk', 'created_at', 'farmer']
    search_fields = ['name', 'description', 'farmer__full_name', 'farmer__user__email']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['is_active']
    list_select_related = ['farmer', 'farmer__user', 'category_fk']
    
    fieldsets = (
        ('Product Information', {
            'fields': ('name', 'description', 'category_fk', 'category')
        }),
        ('Pricing & Inventory', {
            'fields': ('price', 'stock', 'unit')
        }),
        ('Farmer Assignment', {
            'fields': ('farmer',),
            'description': 'Assign the supplying farmer so their dashboard receives the order. Leave blank for an AgroTrade admin listing.'
        }),
        ('Media & Status', {
            'fields': ('image', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
