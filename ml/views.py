from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count
from django.core.exceptions import PermissionDenied
from datetime import datetime
from .models import PricePrediction, Recommendation
from orders.models import OrderItem
from products.models import Product
from .forms import PricePredictionForm
from .services.price_prediction import PricePredictionService
from .services.recommendations import RecommendationService
from .services.current_market import CurrentMarketService
from .services.historical_analysis import HistoricalAnalysisService
from .services.forecasting import ForecastingService


@login_required
def ml_dashboard(request):
    """
    ML Dashboard showing available ML features
    Admin-only view for ML management
    """
    # Only staff can access ML dashboard
    if not request.user.is_staff:
        raise PermissionDenied("ML Dashboard is for administrators only")

    # Initialize services
    prediction_service = PricePredictionService()
    current_market_service = CurrentMarketService()
    historical_service = HistoricalAnalysisService()
    forecast_service = ForecastingService()

    # Get model info
    model_info = prediction_service.get_model_info()
    forecast_info = forecast_service.get_model_info()

    # Current market status
    current_market_available = current_market_service.is_api_key_configured()
    current_data = current_market_service.get_cached_data()

    # Historical analysis
    historical_range = historical_service.get_date_range()

    total_orders = OrderItem.objects.count()
    total_products = Product.objects.count()
    avg_price = Product.objects.aggregate(Avg('price'))['price__avg'] or 0

    context = {
        'total_orders': total_orders,
        'total_products': total_products,
        'avg_price': avg_price,
        'model_available': prediction_service.is_available(),
        'model_info': model_info,
        'forecast_available': forecast_service.is_available(),
        'forecast_info': forecast_info,
        'current_market_available': current_market_available,
        'current_data': current_data,
        'historical_range': historical_range,
    }

    # Use admin-specific template for staff users
    template = 'admin_dashboard/ml/dashboard.html' if request.user.is_staff else 'ml/dashboard.html'
    return render(request, template, context)


@login_required
def price_prediction(request):
    """
    Crop price prediction using trained ML model
    """
    prediction_service = PricePredictionService()

    # Check if model is available
    if not prediction_service.is_available():
        messages.error(request, "Price prediction model is not trained yet. Please train the model first.")
        return render(request, 'ml/model_unavailable.html')

    prediction_result = None

    if request.method == 'POST':
        form = PricePredictionForm(request.POST)
        if form.is_valid():
            try:
                crop = form.cleaned_data['crop']
                state = form.cleaned_data['state']
                month = int(form.cleaned_data['month'])
                year = int(form.cleaned_data['year'])

                # Make prediction using service
                predicted_price = prediction_service.predict(crop, state, month, year)

                if predicted_price is not None:
                    model_info = prediction_service.get_model_info()
                    prediction_result = {
                        'crop': crop,
                        'state': state,
                        'month': month,
                        'year': year,
                        'predicted_price': round(predicted_price, 2),
                        'model_type': model_info['model_type'],
                        'r2': model_info['r2'],
                        'mae': model_info['mae'],
                        'rmse': model_info['rmse'],
                        'dataset_period': model_info['dataset_date_range'],
                    }
                    messages.success(request, f"Predicted price for {crop} in {state}: ₹{predicted_price:.2f} per quintal")
                else:
                    messages.error(request, "Failed to generate prediction. Please check your inputs.")

            except ValueError as e:
                messages.error(request, str(e))
            except Exception as e:
                messages.error(request, f"Error making prediction: {str(e)}")
    else:
        form = PricePredictionForm()

    context = {
        'form': form,
        'prediction_result': prediction_result,
        'model_info': prediction_service.get_model_info(),
    }

    return render(request, 'ml/price_prediction.html', context)


@login_required
def current_market(request):
    """
    Current market prices from Government of India AGMARKNET API
    Available to all authenticated users (farmers, buyers, admin)
    """
    current_market_service = CurrentMarketService()

    # Check API key
    if not current_market_service.is_api_key_configured():
        return render(request, 'ml/current_market_config.html')

    # Get filters from request
    filters = {}
    # The market filter form submits the commodity as `commodity`.
    # Accept the older `crop` parameter as well for existing links.
    commodity = request.GET.get('commodity') or request.GET.get('crop')
    if commodity:
        filters['commodity'] = commodity
    if request.GET.get('state'):
        filters['state'] = request.GET.get('state')
    if request.GET.get('district'):
        filters['district'] = request.GET.get('district')
    if request.GET.get('market'):
        filters['market'] = request.GET.get('market')

    # Get page number
    page = int(request.GET.get('page', 1))
    per_page = 50

    # Fetch data
    force_refresh = request.GET.get('refresh') == '1'
    result = current_market_service.get_latest_data(filters=filters, force_refresh=force_refresh)

    # Pagination
    records = result.get('records', [])
    total_records = len(records)
    total_pages = (total_records + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_records = records[start_idx:end_idx]

    # Generate page range (show max 5 pages around current)
    page_range = []
    if total_pages <= 5:
        page_range = list(range(1, total_pages + 1))
    else:
        if page <= 3:
            page_range = list(range(1, 6))
        elif page >= total_pages - 2:
            page_range = list(range(total_pages - 4, total_pages + 1))
        else:
            page_range = list(range(page - 2, page + 3))

    context = {
        'result': result,
        'filters': filters,
        'states': [
            'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
            'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
            'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
            'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
            'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
            'Andaman and Nicobar Islands', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu',
            'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry',
        ],
        'api_configured': current_market_service.is_api_key_configured(),
        'records': paginated_records,
        'page': page,
        'per_page': per_page,
        'total_records': total_records,
        'total_pages': total_pages,
        'page_range': page_range,
        'prev_page': page - 1 if page > 1 else None,
        'next_page': page + 1 if page < total_pages else None,
        'has_next': page < total_pages,
        'has_prev': page > 1,
    }

    # Use admin-specific template for staff users
    template = 'admin_dashboard/ml/current_market.html' if request.user.is_staff else 'ml/current_market.html'
    return render(request, template, context)


@login_required
def current_market_filter_options(request):
    """Return filter choices from the AGMARKNET records matching the selection."""
    service = CurrentMarketService()
    if not service.is_api_key_configured():
        return JsonResponse({'options': [], 'error': 'Market data API is not configured.'}, status=503)

    kind = request.GET.get('kind')
    filters = {}
    for field in ('commodity', 'state', 'district'):
        value = request.GET.get(field, '').strip()
        if value:
            filters[field] = value

    option_fields = {
        'commodities': 'commodity',
        'states': 'state',
        'districts': 'district',
        'markets': 'market',
    }
    option_field = option_fields.get(kind)
    if not option_field or (kind == 'markets' and not filters.get('district')):
        return JsonResponse({'options': [], 'error': 'Choose valid filters before loading these options.'}, status=400)

    result = service.get_latest_data(filters=filters)
    if not result.get('success'):
        return JsonResponse({'options': [], 'error': result.get('error', 'Could not load options.')}, status=502)

    options = sorted({
        record.get(option_field, '').strip()
        for record in result.get('records', [])
        if record.get(option_field, '').strip()
    }, key=str.casefold)
    return JsonResponse({'options': options})


@login_required
def historical_analysis(request):
    """
    Historical market price analysis
    Available to all authenticated users (farmers, buyers, admin)
    """
    historical_service = HistoricalAnalysisService()
    current_market_service = CurrentMarketService()

    # Get filters
    crop = request.GET.get('crop')
    state = request.GET.get('state')
    market = request.GET.get('market')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    # Validate date range
    date_error = None
    if start_date and end_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            if start_dt > end_dt:
                date_error = "Start date cannot be after end date"
        except ValueError:
            date_error = "Invalid date format. Use YYYY-MM-DD"

    # Get historical dataset date range
    hist_date_range = historical_service.get_date_range()

    # Get historical statistics (only for dates within historical dataset coverage)
    stats = None
    if crop and not date_error:
        stats = historical_service.calculate_statistics(crop, state, market, start_date, end_date)

    # Get historical trends (only for dates within historical dataset coverage)
    yearly_trend = None
    monthly_trend = None
    recent_trend = None

    if crop and not date_error:
        yearly_trend = historical_service.get_yearly_trend(crop, state, market, start_date, end_date)
        monthly_trend = historical_service.get_monthly_trend(crop, state, market, start_date, end_date)
        recent_trend = historical_service.calculate_trend(crop, state, market, start_date, end_date, days=30)

    # Get current market observations for requested date range
    current_observations = None
    if crop and not date_error and current_market_service.is_api_key_configured():
        current_filters = {}
        if crop:
            current_filters['commodity'] = crop
        if state:
            current_filters['state'] = state
        if market:
            current_filters['market'] = market

        current_result = current_market_service.get_latest_data(filters=current_filters, force_refresh=False)
        if current_result.get('success'):
            # Filter by date range if provided
            records = current_result.get('records', [])
            if start_date or end_date:
                filtered_records = []
                for record in records:
                    arrival_date_str = record.get('arrival_date', '')
                    if arrival_date_str:
                        try:
                            # Parse DD/MM/YYYY format
                            parts = arrival_date_str.split('/')
                            if len(parts) == 3:
                                day, month, year = parts
                                record_date = datetime(int(year), int(month), int(day))

                                if start_date:
                                    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                                    if record_date < start_dt:
                                        continue
                                if end_date:
                                    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                                    if record_date > end_dt:
                                        continue

                                filtered_records.append(record)
                        except:
                            continue
                records = filtered_records

            if records:
                current_observations = {
                    'records': records,
                    'count': len(records),
                    'source': current_result.get('source', 'Government of India / AGMARKNET'),
                    'fetched_at': current_result.get('fetched_at'),
                    'is_cached': current_result.get('is_cached', False)
                }

                # If historical trend is empty/has error, try to calculate trend from current data
                if not recent_trend or recent_trend.get('error'):
                    recent_trend = historical_service.calculate_trend_from_current_data(records, start_date, end_date)

    context = {
        'available_crops': historical_service.get_available_crops(),
        'available_states': historical_service.get_available_states(),
        'date_range': hist_date_range,
        'crop': crop,
        'state': state,
        'market': market,
        'start_date': start_date,
        'end_date': end_date,
        'date_error': date_error,
        'stats': stats,
        'yearly_trend': yearly_trend,
        'monthly_trend': monthly_trend,
        'recent_trend': recent_trend,
        'current_observations': current_observations,
    }

    # Use admin-specific template for staff users
    template = 'admin_dashboard/ml/historical_analysis.html' if request.user.is_staff else 'ml/historical_analysis.html'
    return render(request, template, context)


@login_required
def forecast(request):
    """
    Future price forecasting using trained ML model
    Available to all authenticated users (farmers, buyers, admin)
    """
    forecast_service = ForecastingService()

    # Check if model is available
    if not forecast_service.is_available():
        messages.error(request, "Forecasting model is not trained yet. Please run: python manage.py train_forecast_model")
        return render(request, 'ml/model_unavailable.html')

    forecast_result = None

    if request.method == 'POST':
        crop = request.POST.get('crop')
        state = request.POST.get('state')
        market = request.POST.get('market')
        horizon = request.POST.get('horizon', '7')

        try:
            # Validate inputs
            if not crop or not state or not market:
                messages.error(request, "Crop, State, and Market are required fields")
            else:
                if horizon == '7':
                    forecasts = forecast_service.forecast_7_days(crop, state, market)
                elif horizon == '30':
                    forecasts = forecast_service.forecast_30_days(crop, state, market)
                elif horizon == '90':
                    forecasts = forecast_service.forecast_90_days(crop, state, market)
                else:
                    forecasts = forecast_service.forecast_7_days(crop, state, market)

                if forecasts:
                    # Calculate statistics
                    prices = [f['predicted_price'] for f in forecasts]
                    min_price = min(prices)
                    max_price = max(prices)
                    avg_price = sum(prices) / len(prices)
                    first_price = prices[0]
                    last_price = prices[-1]
                    change = last_price - first_price
                    change_percent = (change / first_price * 100) if first_price > 0 else 0

                    forecast_result = {
                        'forecasts': forecasts,
                        'crop': crop,
                        'state': state,
                        'market': market,
                        'horizon': horizon,
                        'model_info': forecast_service.get_model_info(),
                        'statistics': {
                            'min_price': min_price,
                            'max_price': max_price,
                            'avg_price': avg_price,
                            'first_price': first_price,
                            'last_price': last_price,
                            'change': change,
                            'change_percent': change_percent
                        }
                    }
                    messages.success(request, f"Generated {len(forecasts)}-day forecast for {crop}")
                else:
                    messages.error(request, "Failed to generate forecast. Please check that the crop, state, and market are supported by the model.")

        except Exception as e:
            messages.error(request, f"Error generating forecast: {str(e)}")

    context = {
        'available_crops': forecast_service.get_available_crops(),
        'available_states': forecast_service.get_available_states(),
        'available_markets': forecast_service.get_available_markets(),
        'forecast_result': forecast_result,
        'model_info': forecast_service.get_model_info(),
    }

    # Use admin-specific template for staff users
    template = 'admin_dashboard/ml/forecast.html' if request.user.is_staff else 'ml/forecast.html'
    return render(request, template, context)


@staff_member_required
def generate_price_predictions(request):
    """
    Generate price predictions based on historical data (LEGACY - replaced by ML model)
    """
    products = Product.objects.filter(is_active=True)
    predictions = []

    for product in products:
        # Simple heuristic-based prediction for demo
        # In production, this would use a trained ML model
        historical_avg = OrderItem.objects.filter(
            product=product
        ).aggregate(Avg('unit_price'))['unit_price__avg']

        if historical_avg:
            predicted_price = historical_avg * 1.05  # 5% inflation adjustment
            confidence = 0.7 if OrderItem.objects.filter(product=product).count() >= 5 else 0.4
        else:
            predicted_price = product.price
            confidence = 0.2

        pred, created = PricePrediction.objects.get_or_create(
            product=product,
            defaults={
                'predicted_price': predicted_price,
                'confidence': confidence,
                'notes': 'Generated using historical average with 5% adjustment'
            }
        )

        if not created:
            pred.predicted_price = predicted_price
            pred.confidence = confidence
            pred.save()

        predictions.append(pred)

    context = {
        'predictions': predictions,
        'total_generated': len(predictions),
    }

    return render(request, 'ml/price_predictions.html', context)


@staff_member_required
def generate_recommendations(request):
    """
    Generate product recommendations based on category and popularity
    """
    products = Product.objects.filter(is_active=True)
    recommendations = []

    for product in products:
        # Find products in same category
        if product.category_fk:
            similar_products = Product.objects.filter(
                category_fk=product.category_fk,
                is_active=True
            ).exclude(id=product.id)[:5]

            for similar in similar_products:
                # Simple scoring based on stock and price
                score = (similar.stock / 100) * 0.5 + (100 / similar.price) * 0.5
                reason = f"Similar category: {product.category_fk.name}"

                rec, created = Recommendation.objects.get_or_create(
                    base_product=product,
                    recommended_product=similar,
                    defaults={
                        'score': score,
                        'reason': reason
                    }
                )

                if not created:
                    rec.score = score
                    rec.reason = reason
                    rec.save()

                recommendations.append(rec)

    context = {
        'recommendations': recommendations[:20],
        'total_generated': len(recommendations),
    }

    return render(request, 'ml/recommendations.html', context)


@staff_member_required
def generate_price_predictions(request):
    """
    Generate price predictions based on historical data (LEGACY - replaced by ML model)
    """
    products = Product.objects.filter(is_active=True)
    predictions = []

    for product in products:
        # Simple heuristic-based prediction for demo
        # In production, this would use a trained ML model
        historical_avg = OrderItem.objects.filter(
            product=product
        ).aggregate(Avg('unit_price'))['unit_price__avg']

        if historical_avg:
            predicted_price = historical_avg * 1.05  # 5% inflation adjustment
            confidence = 0.7 if OrderItem.objects.filter(product=product).count() >= 5 else 0.4
        else:
            predicted_price = product.price
            confidence = 0.2

        pred, created = PricePrediction.objects.get_or_create(
            product=product,
            defaults={
                'predicted_price': predicted_price,
                'confidence': confidence,
                'notes': 'Generated using historical average with 5% adjustment'
            }
        )

        if not created:
            pred.predicted_price = predicted_price
            pred.confidence = confidence
            pred.save()

        predictions.append(pred)

    context = {
        'predictions': predictions,
        'total_generated': len(predictions),
    }

    return render(request, 'ml/price_predictions.html', context)


@staff_member_required
def generate_recommendations(request):
    """
    Generate product recommendations based on category and popularity
    """
    products = Product.objects.filter(is_active=True)
    recommendations = []

    for product in products:
        # Find products in same category
        if product.category_fk:
            similar_products = Product.objects.filter(
                category_fk=product.category_fk,
                is_active=True
            ).exclude(id=product.id)[:5]

            for similar in similar_products:
                # Simple scoring based on stock and price
                score = (similar.stock / 100) * 0.5 + (100 / similar.price) * 0.5
                reason = f"Similar category: {product.category_fk.name}"

                rec, created = Recommendation.objects.get_or_create(
                    base_product=product,
                    recommended_product=similar,
                    defaults={
                        'score': score,
                        'reason': reason
                    }
                )

                if not created:
                    rec.score = score
                    rec.reason = reason
                    rec.save()

                recommendations.append(rec)

    context = {
        'recommendations': recommendations[:20],
        'total_generated': len(recommendations),
    }

    return render(request, 'ml/recommendations.html', context)


@staff_member_required
def generate_price_predictions(request):
    """
    Generate price predictions based on historical data (LEGACY - replaced by ML model)
    """
    products = Product.objects.filter(is_active=True)
    predictions = []

    for product in products:
        # Simple heuristic-based prediction for demo
        # In production, this would use a trained ML model
        historical_avg = OrderItem.objects.filter(
            product=product
        ).aggregate(Avg('unit_price'))['unit_price__avg']

        if historical_avg:
            predicted_price = historical_avg * 1.05  # 5% inflation adjustment
            confidence = 0.7 if OrderItem.objects.filter(product=product).count() >= 5 else 0.4
        else:
            predicted_price = product.price
            confidence = 0.2

        pred, created = PricePrediction.objects.get_or_create(
            product=product,
            defaults={
                'predicted_price': predicted_price,
                'confidence': confidence,
                'notes': 'Generated using historical average with 5% adjustment'
            }
        )

        if not created:
            pred.predicted_price = predicted_price
            pred.confidence = confidence
            pred.save()

        predictions.append(pred)

    context = {
        'predictions': predictions,
        'total_generated': len(predictions),
    }

    return render(request, 'ml/price_predictions.html', context)


@staff_member_required
def generate_recommendations(request):
    """
    Generate product recommendations based on category and popularity
    """
    products = Product.objects.filter(is_active=True)
    recommendations = []

    for product in products:
        # Find products in same category
        if product.category_fk:
            similar_products = Product.objects.filter(
                category_fk=product.category_fk,
                is_active=True
            ).exclude(id=product.id)[:5]

            for similar in similar_products:
                # Simple scoring based on stock and price
                score = (similar.stock / 100) * 0.5 + (100 / similar.price) * 0.5
                reason = f"Similar category: {product.category_fk.name}"

                rec, created = Recommendation.objects.get_or_create(
                    base_product=product,
                    recommended_product=similar,
                    defaults={
                        'score': score,
                        'reason': reason
                    }
                )

                if not created:
                    rec.score = score
                    rec.reason = reason
                    rec.save()

                recommendations.append(rec)

    context = {
        'recommendations': recommendations[:20],
        'total_generated': len(recommendations),
    }

    return render(request, 'ml/recommendations.html', context)
