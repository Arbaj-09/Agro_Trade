from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),

    # Accounts / Home
    path('', include('accounts.urls')),

    # Products
    path('products/', include('products.urls')),

    # Cart
    path('cart/', include('cart.urls')),

    # Orders
    path('', include('orders.urls')),
    
    # Admin Dashboard
    path('admin-dashboard/', include('admin_dashboard.urls')),
    
    # ML Module
    path('ml/', include('ml.urls')),
]


urlpatterns += static(
    settings.MEDIA_URL,
    document_root=settings.MEDIA_ROOT
)