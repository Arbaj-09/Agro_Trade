from django.contrib import admin
from .models import Farmer, Buyer, ContactMessage

@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user_email', 'phone', 'city', 'state', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'created_at', 'state', 'city']
    search_fields = ['full_name', 'user__email', 'phone', 'city']
    readonly_fields = ['created_at', 'updated_at']
    list_select_related = ['user']
    
    def user_email(self, obj):
        return obj.user.email if obj.user else 'N/A'
    user_email.short_description = 'Email'
    
    fieldsets = (
        ('User Account', {
            'fields': ('user',)
        }),
        ('Farmer Profile', {
            'fields': ('full_name', 'phone', 'address', 'city', 'state', 'pincode', 'is_approved')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Buyer)
class BuyerAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user_email', 'phone', 'city', 'state', 'created_at']
    list_filter = ['created_at', 'state', 'city']
    search_fields = ['full_name', 'user__email', 'phone', 'city']
    readonly_fields = ['created_at', 'updated_at']
    list_select_related = ['user']
    
    def user_email(self, obj):
        return obj.user.email if obj.user else 'N/A'
    user_email.short_description = 'Email'
    
    fieldsets = (
        ('User Account', {
            'fields': ('user',)
        }),
        ('Buyer Profile', {
            'fields': ('full_name', 'phone', 'address', 'city', 'state', 'pincode')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['name', 'email', 'subject']
    readonly_fields = ['created_at']
    actions = ['mark_as_read']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "Mark selected messages as read"
