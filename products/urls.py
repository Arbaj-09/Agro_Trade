from django.urls import path
from . import views

urlpatterns = [
    path('', views.products, name='products'),
    path('product-details/<int:product_id>/', views.product_details, name='product_details'),
    # Category management
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('categories/<int:category_id>/', views.category_detail, name='category_detail'),
    path('categories/<int:category_id>/update/', views.category_update, name='category_update'),
    path('categories/<int:category_id>/delete/', views.category_delete, name='category_delete'),
]