from django.urls import path
from . import views

urlpatterns = [
    path('', views.cart, name='cart'),
    path('add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('buy-now/<int:product_id>/', views.buy_now, name='buy_now'),
    path('increase/<int:cart_item_id>/', views.increase_quantity, name='increase_quantity'),
    path('decrease/<int:cart_item_id>/', views.decrease_quantity, name='decrease_quantity'),
    path('remove/<int:cart_item_id>/', views.remove_from_cart, name='remove_from_cart'),
]