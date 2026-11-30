from django.urls import path
from . import views
from . import views_farmer
from . import views_buyer

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Farmer URLs
    path('farmer/dashboard/', views_farmer.farmer_dashboard, name='farmer_dashboard'),
    path('farmer/products/', views_farmer.farmer_products, name='farmer_products'),
    path('farmer/orders/', views_farmer.farmer_orders, name='farmer_orders'),
    path('farmer/order/<int:order_item_id>/', views_farmer.farmer_order_detail, name='farmer_order_detail'),
    path('farmer/reports/', views_farmer.farmer_reports, name='farmer_reports'),
    path('farmer/product/add/', views_farmer.farmer_product_add, name='farmer_product_add'),
    path('farmer/product/edit/<int:product_id>/', views_farmer.farmer_product_edit, name='farmer_product_edit'),
    path('farmer/product/delete/<int:product_id>/', views_farmer.farmer_product_delete, name='farmer_product_delete'),
    path('farmer/order/update/<int:order_item_id>/', views_farmer.farmer_order_update, name='farmer_order_update'),
    
    # Buyer URLs
    path('buyer/dashboard/', views_buyer.buyer_dashboard, name='buyer_dashboard'),
    path('buyer/orders/', views_buyer.buyer_orders, name='buyer_orders'),
    path('buyer/orders/<int:order_id>/', views_buyer.buyer_order_detail, name='buyer_order_detail'),
    path('buyer/profile/', views_buyer.buyer_profile, name='buyer_profile'),
]