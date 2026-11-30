from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('', views.admin_dashboard, name='admin_dashboard'),
    
    # Farmer Management
    path('farmers/', views.admin_farmers, name='admin_farmers'),
    path('farmers/<int:farmer_id>/', views.admin_farmer_detail, name='admin_farmer_detail'),
    path('farmers/<int:farmer_id>/edit/', views.admin_farmer_edit, name='admin_farmer_edit'),
    path('farmers/<int:farmer_id>/reset-password/', views.admin_farmer_reset_password, name='admin_farmer_reset_password'),
    path('farmers/<int:farmer_id>/toggle-approval/', views.admin_farmer_toggle_approval, name='admin_farmer_toggle_approval'),
    
    # Buyer Management
    path('buyers/', views.admin_buyers, name='admin_buyers'),
    path('buyers/<int:buyer_id>/', views.admin_buyer_detail, name='admin_buyer_detail'),
    path('buyers/<int:buyer_id>/edit/', views.admin_buyer_edit, name='admin_buyer_edit'),
    path('buyers/<int:buyer_id>/reset-password/', views.admin_buyer_reset_password, name='admin_buyer_reset_password'),
    
    # Product Management
    path('products/', views.admin_products, name='admin_products'),
    path('products/<int:product_id>/', views.admin_product_detail, name='admin_product_detail'),
    path('products/<int:product_id>/toggle-active/', views.admin_product_toggle_active, name='admin_product_toggle_active'),
    
    # Category Management
    path('categories/', views.admin_categories, name='admin_categories'),
    
    # Order Management
    path('orders/', views.admin_orders, name='admin_orders'),
    path('orders/<int:order_id>/', views.admin_order_detail, name='admin_order_detail'),
    
    # Contact Messages
    path('contact-messages/', views.admin_contact_messages, name='admin_contact_messages'),
    path('contact-messages/<int:message_id>/', views.admin_contact_message_detail, name='admin_contact_message_detail'),
    
    # Admin Profile
    path('profile/', views.admin_profile, name='admin_profile'),
    
    # ML & Market Intelligence
    path('dataset/', views.admin_dataset, name='admin_dataset'),
    path('model-training/', views.admin_model_training, name='admin_model_training'),
    path('model-metrics/', views.admin_model_metrics, name='admin_model_metrics'),
    
    # Reports
    path('reports/sales/', views.admin_sales_report, name='admin_sales_report'),
    path('reports/farmer/', views.admin_farmer_report, name='admin_farmer_report'),
    path('reports/product/', views.admin_product_report, name='admin_product_report'),
]
