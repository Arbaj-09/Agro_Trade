from django.urls import path
from . import views

urlpatterns = [
    path('', views.ml_dashboard, name='ml_dashboard'),
    path('price-prediction/', views.price_prediction, name='price_prediction'),
    path('price-predictions/', views.generate_price_predictions, name='price_predictions'),
    path('recommendations/', views.generate_recommendations, name='recommendations'),
    path('current-market/', views.current_market, name='current_market'),
    path('current-market/filter-options/', views.current_market_filter_options, name='current_market_filter_options'),
    path('historical-analysis/', views.historical_analysis, name='historical_analysis'),
    path('forecast/', views.forecast, name='forecast'),
]
