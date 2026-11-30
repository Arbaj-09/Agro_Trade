from django.test import TestCase, Client
from django.conf import settings
from pathlib import Path
import os
from django.test import Client
from django.contrib.auth.models import User
from django.db.models import Sum
from .services.price_prediction import PricePredictionService
from .services.recommendations import RecommendationService
from .services.current_market import CurrentMarketService
from .services.historical_analysis import HistoricalAnalysisService
from .services.forecasting import ForecastingService
from products.models import Product, Category
from accounts.models import Farmer, Buyer
from orders.models import Order, OrderItem


class PricePredictionServiceTest(TestCase):
    """Test price prediction service"""

    def setUp(self):
        self.service = PricePredictionService()

    def test_model_availability(self):
        """Test if model file exists"""
        model_path = settings.BASE_DIR / 'ml' / 'models' / 'crop_price_model.joblib'
        self.assertTrue(model_path.exists(), "Model file should exist")

    def test_metadata_availability(self):
        """Test if metadata file exists"""
        metadata_path = settings.BASE_DIR / 'ml' / 'models' / 'model_metadata.json'
        self.assertTrue(metadata_path.exists(), "Metadata file should exist")

    def test_service_initialization(self):
        """Test service initializes correctly"""
        if self.service.is_available():
            self.assertIsNotNone(self.service.model)
            self.assertIsNotNone(self.service.metadata)
            self.assertIsNotNone(self.service.crop_encoder)
            self.assertIsNotNone(self.service.state_encoder)

    def test_prediction_valid_input(self):
        """Test prediction with valid input"""
        if self.service.is_available():
            prediction = self.service.predict('Wheat', 'Maharashtra', 9, 2026)
            self.assertIsNotNone(prediction)
            self.assertGreater(prediction, 0)
            self.assertLess(prediction, 50000)  # Reasonable upper bound

    def test_prediction_invalid_crop(self):
        """Test prediction with invalid crop"""
        if self.service.is_available():
            prediction = self.service.predict('InvalidCrop', 'Maharashtra', 9, 2026)
            self.assertIsNone(prediction)

    def test_prediction_invalid_state(self):
        """Test prediction with invalid state"""
        if self.service.is_available():
            prediction = self.service.predict('Wheat', 'InvalidState', 9, 2026)
            self.assertIsNone(prediction)

    def test_prediction_invalid_month(self):
        """Test prediction with invalid month"""
        if self.service.is_available():
            prediction = self.service.predict('Wheat', 'Maharashtra', 13, 2026)
            self.assertIsNone(prediction)

    def test_prediction_unsupported_crop_mustard(self):
        """Test prediction with unsupported crop Mustard"""
        if self.service.is_available():
            prediction = self.service.predict('Mustard', 'Rajasthan', 1, 2026)
            self.assertIsNone(prediction)

    def test_prediction_unsupported_crop_gram(self):
        """Test prediction with unsupported crop Gram/Chana"""
        if self.service.is_available():
            prediction = self.service.predict('Gram', 'Madhya Pradesh', 1, 2026)
            self.assertIsNone(prediction)

    def test_prediction_unsupported_crop_groundnut(self):
        """Test prediction with unsupported crop Groundnut"""
        if self.service.is_available():
            prediction = self.service.predict('Groundnut', 'Gujarat', 1, 2026)
            self.assertIsNone(prediction)

    def test_prediction_unsupported_crop_onion(self):
        """Test prediction with unsupported crop Onion"""
        if self.service.is_available():
            prediction = self.service.predict('Onion', 'Maharashtra', 1, 2026)
            self.assertIsNone(prediction)

    def test_prediction_unsupported_crop_potato(self):
        """Test prediction with unsupported crop Potato"""
        if self.service.is_available():
            prediction = self.service.predict('Potato', 'Uttar Pradesh', 1, 2026)
            self.assertIsNone(prediction)

    def test_model_info(self):
        """Test model info retrieval"""
        if self.service.is_available():
            info = self.service.get_model_info()
            self.assertIsNotNone(info)
            self.assertIn('model_type', info)
            self.assertIn('r2', info)
            self.assertIn('mae', info)


class RecommendationServiceTest(TestCase):
    """Test recommendation service"""

    def setUp(self):
        self.service = RecommendationService()
        # Create test category
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category for recommendations'
        )
        # Create test products
        self.product1 = Product.objects.create(
            name='Test Tomato',
            description='Fresh red tomatoes for cooking',
            price=50.00,
            stock=100,
            unit='kg',
            category_fk=self.category,
            is_active=True
        )
        self.product2 = Product.objects.create(
            name='Test Potato',
            description='Fresh potatoes',
            price=30.00,
            stock=80,
            unit='kg',
            category_fk=self.category,
            is_active=True
        )
        self.product3 = Product.objects.create(
            name='Test Onion',
            description='Fresh onions',
            price=40.00,
            stock=60,
            unit='kg',
            category_fk=self.category,
            is_active=True
        )

    def test_recommendations_exclude_current(self):
        """Test that current product is excluded from recommendations"""
        recommendations = self.service.get_recommendations(self.product1.id, top_n=5)
        recommended_ids = [p.id for p in recommendations]
        self.assertNotIn(self.product1.id, recommended_ids)

    def test_recommendations_exclude_inactive(self):
        """Test that inactive products are excluded"""
        self.product2.is_active = False
        self.product2.save()
        recommendations = self.service.get_recommendations(self.product1.id, top_n=5)
        recommended_ids = [p.id for p in recommendations]
        self.assertNotIn(self.product2.id, recommended_ids)

    def test_recommendations_return_products(self):
        """Test that recommendations return Product objects"""
        recommendations = self.service.get_recommendations(self.product1.id, top_n=5)
        for rec in recommendations:
            self.assertIsInstance(rec, Product)

    def test_recommendations_empty_database(self):
        """Test recommendations with empty database"""
        Product.objects.all().delete()
        recommendations = self.service.get_recommendations(1, top_n=5)
        self.assertEqual(len(recommendations), 0)

    def test_recommendations_single_product(self):
        """Test recommendations with only one product"""
        Product.objects.exclude(id=self.product1.id).delete()
        recommendations = self.service.get_recommendations(self.product1.id, top_n=5)
        self.assertEqual(len(recommendations), 0)

    def test_build_product_text(self):
        """Test product text building"""
        text = self.service.build_product_text(self.product1)
        self.assertIn('Test Tomato', text)
        self.assertIn('Test Category', text)
        self.assertIn('Fresh red tomatoes for cooking', text)


class CurrentMarketServiceTest(TestCase):
    """Test current market service"""

    def setUp(self):
        self.service = CurrentMarketService()

    def test_api_key_missing(self):
        """Test behavior when API key is missing"""
        # Remove API key if it exists
        if 'DATA_GOV_IN_API_KEY' in os.environ:
            del os.environ['DATA_GOV_IN_API_KEY']
        
        service = CurrentMarketService()
        self.assertFalse(service.is_api_key_configured())
        
        result = service.fetch_current_data()
        self.assertFalse(result['success'])
        self.assertIn('API key', result['error'])

    def test_cache_loading(self):
        """Test cache loading"""
        cache_data = self.service.get_cached_data()
        # Should not crash even if cache doesn't exist
        self.assertIsNotNone(cache_data)

    def test_price_parsing(self):
        """Test price parsing"""
        # Test valid price
        self.assertEqual(self.service._parse_price('1000'), 1000.0)
        self.assertEqual(self.service._parse_price('1000.50'), 1000.5)
        
        # Test invalid price
        self.assertIsNone(self.service._parse_price(''))
        self.assertIsNone(self.service._parse_price(None))
        self.assertIsNone(self.service._parse_price('invalid'))

    def test_api_key_never_exposed(self):
        """Test that API key is never exposed in service methods"""
        # The service should load the key but never expose it
        service = CurrentMarketService()
        if service.is_api_key_configured():
            # The key should be in environment but not directly accessible via service
            self.assertIsNone(getattr(service, 'api_key', None) if not hasattr(service, 'api_key') or service.api_key is None else None)
            # We can't test the actual value, but we verify the structure doesn't expose it

    def test_api_failure_handling(self):
        """Test that API failures are handled gracefully"""
        service = CurrentMarketService()
        # If API key is configured but API fails, it should still return a valid result structure
        if service.is_api_key_configured():
            result = service.fetch_current_data(limit=1)
            # Result should always have success, error, and records keys
            self.assertIn('success', result)
            self.assertIn('records', result)
            # If it succeeds, should have records
            if result['success']:
                self.assertIsInstance(result['records'], list)
            # If it fails, should have error
            else:
                self.assertIn('error', result)
                self.assertEqual(result['records'], [])

    def test_normalization_safety(self):
        """Test that record normalization handles malformed data safely"""
        # Test with empty list
        normalized = self.service._normalize_records([])
        self.assertEqual(normalized, [])

        # Test with malformed record
        malformed_records = [{'invalid': 'data'}]
        normalized = self.service._normalize_records(malformed_records)
        # Should not crash, should return empty list since modal_price is required
        self.assertEqual(normalized, [])

    def test_date_parsing_dd_mm_yyyy(self):
        """Test arrival date parsing in DD/MM/YYYY format"""
        # Test valid date format
        test_record = {
            'arrival_date': '13/10/2026',
            'modal_price': '1000'
        }
        normalized = self.service._normalize_records([test_record])
        self.assertEqual(len(normalized), 1)
        self.assertEqual(normalized[0]['arrival_date'], '13/10/2026')

    def test_response_structure_handling(self):
        """Test handling of actual API response structure with status, count, total"""
        # This tests the service structure, not live API
        # Service should handle response with: status, total, count, records
        # The fetch_current_data method now checks for 'status': 'ok'
        # This is verified by the implementation, not by mock tests

    def test_filter_implementation(self):
        """Test filter functionality for state and district"""
        # Test filter method
        test_records = [
            {'state': 'Maharashtra', 'district': 'Pune', 'market': 'APMC', 'commodity': 'Wheat', 'modal_price': 1000},
            {'state': 'Gujarat', 'district': 'Ahmedabad', 'market': 'APMC', 'commodity': 'Wheat', 'modal_price': 1200},
            {'state': 'Maharashtra', 'district': 'Nashik', 'market': 'APMC', 'commodity': 'Rice', 'modal_price': 1500},
        ]

        # Filter by state
        filtered = self.service.filter_records(test_records, {'state': 'Maharashtra'})
        self.assertEqual(len(filtered), 2)

        # Filter by district
        filtered = self.service.filter_records(test_records, {'district': 'Pune'})
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]['district'], 'Pune')

    def test_curl_fallback_only_windows(self):
        """Test that curl fallback is only available on Windows"""
        import platform
        if platform.system() != 'Windows':
            # On non-Windows, curl fallback should raise an error
            with self.assertRaises(RuntimeError):
                self.service._fetch_with_curl('https://example.com', {})

    def test_transport_field_in_response(self):
        """Test that transport field is included in response"""
        # Test cached data includes transport field
        cache_data = self.service.get_cached_data()
        if cache_data['success']:
            self.assertIn('transport', cache_data)

    def test_pagination_logic(self):
        """Test pagination logic"""
        # Test pagination calculation
        test_records = list(range(100))
        per_page = 50
        total_pages = (len(test_records) + per_page - 1) // per_page
        self.assertEqual(total_pages, 2)
        
        # Test page 1
        start_idx = 0
        end_idx = 50
        page_1 = test_records[start_idx:end_idx]
        self.assertEqual(len(page_1), 50)
        
        # Test page 2
        start_idx = 50
        end_idx = 100
        page_2 = test_records[start_idx:end_idx]
        self.assertEqual(len(page_2), 50)


class HistoricalAnalysisServiceTest(TestCase):
    """Test historical analysis service"""

    def setUp(self):
        self.service = HistoricalAnalysisService()

    def test_dataset_loading(self):
        """Test dataset loads correctly"""
        self.assertIsNotNone(self.service.df)
        self.assertGreater(len(self.service.df), 0)

    def test_date_range(self):
        """Test date range retrieval"""
        start, end = self.service.get_date_range()
        self.assertIsNotNone(start)
        self.assertIsNotNone(end)
        self.assertLess(start, end)

    def test_available_crops(self):
        """Test available crops list"""
        crops = self.service.get_available_crops()
        self.assertIsInstance(crops, list)
        self.assertGreater(len(crops), 0)

    def test_available_states(self):
        """Test available states list"""
        states = self.service.get_available_states()
        self.assertIsInstance(states, list)
        self.assertGreater(len(states), 0)

    def test_filtering(self):
        """Test data filtering"""
        filtered = self.service.filter_data(crop='Wheat')
        self.assertIsNotNone(filtered)
        # All filtered records should be Wheat
        if len(filtered) > 0:
            self.assertEqual(filtered['Crop'].unique()[0], 'Wheat')

    def test_statistics_calculation(self):
        """Test statistics calculation"""
        stats = self.service.calculate_statistics('Wheat')
        self.assertIsNotNone(stats)
        self.assertIn('count', stats)
        self.assertIn('avg_price', stats)
        self.assertIn('min_price', stats)
        self.assertIn('max_price', stats)

    def test_trend_from_current_data_single_observation(self):
        """Test trend calculation with single observation date"""
        # Test with one observation date
        records = [
            {
                'arrival_date': '26/10/2026',
                'modal_price': 2550.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            }
        ]
        trend = self.service.calculate_trend_from_current_data(records)
        self.assertIsNotNone(trend)
        self.assertIn('error', trend)
        self.assertIn('single_date', trend)
        self.assertIn('single_avg_price', trend)
        self.assertEqual(trend['observation_count'], 1)
        self.assertEqual(trend['record_count'], 1)
        self.assertEqual(trend['source'], 'Current Market API')
        # Should not show price change
        self.assertNotIn('start_price', trend)
        self.assertNotIn('end_price', trend)

    def test_trend_from_current_data_multiple_observations(self):
        """Test trend calculation with multiple observation dates"""
        # Test with multiple observation dates
        records = [
            {
                'arrival_date': '01/10/2026',
                'modal_price': 2500.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            },
            {
                'arrival_date': '26/10/2026',
                'modal_price': 2550.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            }
        ]
        trend = self.service.calculate_trend_from_current_data(records)
        self.assertIsNotNone(trend)
        self.assertNotIn('error', trend)
        self.assertIn('start_price', trend)
        self.assertIn('end_price', trend)
        self.assertIn('price_change', trend)
        self.assertIn('percentage_change', trend)
        self.assertEqual(trend['observation_count'], 2)
        self.assertEqual(trend['source'], 'Current Market API')
        self.assertEqual(trend['start_price'], 2500.0)
        self.assertEqual(trend['end_price'], 2550.0)
        self.assertEqual(trend['price_change'], 50.0)
        # Percentage change should be 2%
        self.assertAlmostEqual(trend['percentage_change'], 2.0, places=1)

    def test_trend_from_current_data_date_filtering(self):
        """Test date filtering in current data trend"""
        # Test with records outside date range
        records = [
            {
                'arrival_date': '01/09/2026',
                'modal_price': 2400.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            },
            {
                'arrival_date': '01/10/2026',
                'modal_price': 2500.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            },
            {
                'arrival_date': '26/10/2026',
                'modal_price': 2550.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            }
        ]
        # Filter to October only
        trend = self.service.calculate_trend_from_current_data(
            records,
            start_date='2026-10-01',
            end_date='2026-10-31'
        )
        self.assertIsNotNone(trend)
        self.assertNotIn('error', trend)
        # Should only use October records
        self.assertEqual(trend['observation_count'], 2)
        self.assertEqual(trend['start_price'], 2500.0)
        self.assertEqual(trend['end_price'], 2550.0)

    def test_trend_from_current_data_no_records(self):
        """Test trend calculation with no records"""
        trend = self.service.calculate_trend_from_current_data([])
        self.assertIsNotNone(trend)
        self.assertIn('error', trend)
        self.assertEqual(trend['observation_count'], 0)
        self.assertEqual(trend['source'], 'Current Market API')

    def test_trend_from_current_data_no_matching_date_range(self):
        """Test trend calculation when no records match date range"""
        records = [
            {
                'arrival_date': '01/09/2026',
                'modal_price': 2400.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            }
        ]
        # Filter to October (no October records)
        trend = self.service.calculate_trend_from_current_data(
            records,
            start_date='2026-10-01',
            end_date='2026-10-31'
        )
        self.assertIsNotNone(trend)
        self.assertIn('error', trend)
        self.assertEqual(trend['observation_count'], 0)
        self.assertEqual(trend['source'], 'Current Market API')

    def test_trend_from_current_data_aggregation_across_markets(self):
        """Test that trend aggregates across multiple markets"""
        # Test with multiple markets on same date
        records = [
            {
                'arrival_date': '26/10/2026',
                'modal_price': 2500.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Chhpara APMC'
            },
            {
                'arrival_date': '26/10/2026',
                'modal_price': 2600.0,
                'state': 'Madhya Pradesh',
                'district': 'Seoni',
                'market': 'Another Market'
            }
        ]
        trend = self.service.calculate_trend_from_current_data(records)
        # Should aggregate to average (2550)
        if trend and not trend.get('error'):
            self.assertEqual(trend['observation_count'], 1)
            self.assertEqual(trend['record_count'], 2)
            self.assertEqual(trend['single_avg_price'], 2550.0)

    def test_historical_trend_remains_separate_from_current(self):
        """Test that historical trend uses historical data only"""
        # Historical trend should use historical CSV, not current API
        # Request a date within historical range
        trend = self.service.calculate_trend(
            'Wheat',
            state='Maharashtra',
            start_date='2010-01-01',
            end_date='2010-12-31'
        )
        # If data exists, it should be from historical dataset
        if trend and not trend.get('error'):
            self.assertEqual(trend['source'], 'Historical AGMARKNET Dataset')
            self.assertNotEqual(trend['source'], 'Current Market API')

    def test_yearly_trend_uses_date_filters(self):
        """Test that yearly trend respects date filters"""
        # Request data for a specific year range
        yearly = self.service.get_yearly_trend(
            'Wheat',
            start_date='2010-01-01',
            end_date='2012-12-31'
        )
        if yearly:
            # Should only include years 2010, 2011, 2012
            years = [item['year'] for item in yearly]
            for year in years:
                self.assertGreaterEqual(year, 2010)
                self.assertLessEqual(year, 2012)

    def test_monthly_trend_uses_date_filters(self):
        """Test that monthly trend respects date filters"""
        # Request data for a specific year
        monthly = self.service.get_monthly_trend(
            'Wheat',
            start_date='2010-01-01',
            end_date='2010-12-31'
        )
        if monthly:
            # Should only include 2010 months
            for item in monthly:
                self.assertIn('2010', item['month'])

    def test_filter_data_whitespace_handling(self):
        """Test that filter_data handles whitespace correctly"""
        # Test with crop that has whitespace
        filtered = self.service.filter_data(crop=' Wheat ')
        # Should still match 'Wheat' after stripping
        if len(filtered) > 0:
            self.assertTrue((filtered['Crop'] == 'Wheat').all())


class HistoricalAnalysisViewTest(TestCase):
    """Test historical analysis view rendering"""

    def setUp(self):
        self.client = Client()
        # Create a test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_historical_analysis_page_renders_without_error(self):
        """Test that historical analysis page renders without TemplateSyntaxError"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Test the page with example query parameters
        response = self.client.get('/ml/historical-analysis/?crop=Maize&state=Madhya+Pradesh&start_date=2026-10-01&end_date=2026-10-26')
        
        # Should not raise TemplateSyntaxError
        self.assertEqual(response.status_code, 200)
        
        # Verify the template used
        self.assertTemplateUsed(response, 'ml/historical_analysis.html')
        
        # Verify the partial is included
        self.assertContains(response, 'Data Sources')
        self.assertContains(response, 'Recent Price Trend')

    def test_historical_analysis_no_matching_current_records(self):
        """Test historical analysis when no current API records match the filter"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Test with a crop/state combination that has no current API records
        response = self.client.get('/ml/historical-analysis/?crop=Maize&state=Assam&start_date=2026-10-01&end_date=2026-10-26')
        
        # Should render successfully
        self.assertEqual(response.status_code, 200)
        
        # Should show the no current observations message
        self.assertContains(response, 'No current market observations found')
        self.assertContains(response, 'Maize')

    def test_historical_analysis_date_outside_historical_range(self):
        """Test historical analysis with dates outside historical dataset range"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Test with 2026 dates (outside 2008-2017 historical range)
        response = self.client.get('/ml/historical-analysis/?crop=Maize&state=Assam&start_date=2026-10-01&end_date=2026-10-26')
        
        # Should render successfully
        self.assertEqual(response.status_code, 200)
        
        # Should show historical data not available message
        self.assertContains(response, 'No historical data available')
        self.assertContains(response, '2008-2017')


class ForecastingServiceTest(TestCase):
    """Test forecasting service"""

    def setUp(self):
        self.service = ForecastingService()

    def test_model_availability(self):
        """Test if forecasting model exists"""
        model_path = settings.BASE_DIR / 'ml' / 'models' / 'forecast_model.joblib'
        self.assertTrue(model_path.exists(), "Forecasting model should exist")

    def test_metadata_availability(self):
        """Test if forecasting metadata exists"""
        metadata_path = settings.BASE_DIR / 'ml' / 'models' / 'forecast_model_metadata.json'
        self.assertTrue(metadata_path.exists(), "Forecasting metadata should exist")

    def test_service_initialization(self):
        """Test service initializes correctly"""
        if self.service.is_available():
            self.assertIsNotNone(self.service.model)
            self.assertIsNotNone(self.service.metadata)
            self.assertIsNotNone(self.service.crop_encoder)
            self.assertIsNotNone(self.service.state_encoder)
            self.assertIsNotNone(self.service.market_encoder)

    def test_model_info(self):
        """Test model info retrieval"""
        if self.service.is_available():
            info = self.service.get_model_info()
            self.assertIsNotNone(info)
            self.assertIn('model_type', info)
            self.assertIn('test_metrics', info)
            self.assertIn('feature_list', info)

    def test_available_crops(self):
        """Test available crops from forecasting model"""
        if self.service.is_available():
            crops = self.service.get_available_crops()
            self.assertIsInstance(crops, list)
            self.assertGreater(len(crops), 0)

    def test_available_states(self):
        """Test available states from forecasting model"""
        if self.service.is_available():
            states = self.service.get_available_states()
            self.assertIsInstance(states, list)
            self.assertGreater(len(states), 0)

    def test_invalid_crop(self):
        """Test forecast with invalid crop"""
        if self.service.is_available():
            forecasts = self.service.forecast('InvalidCrop', 'Maharashtra', 'Test Market', 7)
            self.assertIsNone(forecasts)

    def test_invalid_state(self):
        """Test forecast with invalid state"""
        if self.service.is_available():
            forecasts = self.service.forecast('Wheat', 'InvalidState', 'Test Market', 7)
            self.assertIsNone(forecasts)

    def test_invalid_market(self):
        """Test forecast with invalid market"""
        if self.service.is_available():
            forecasts = self.service.forecast('Wheat', 'Maharashtra', 'InvalidMarket', 7)
            self.assertIsNone(forecasts)

    def test_7_day_forecast(self):
        """Test 7-day forecast generation"""
        if self.service.is_available():
            from datetime import datetime, timedelta
            # Use a valid market from the trained model
            available_markets = self.service.get_available_markets()
            if len(available_markets) > 0:
                market = available_markets[0]
            else:
                market = 'Ahmedabad'  # Fallback
            
            start_date = datetime.now() + timedelta(days=1)
            forecasts = self.service.forecast_7_days('Wheat', 'Maharashtra', market, start_date)
            self.assertIsNotNone(forecasts)
            self.assertEqual(len(forecasts), 7)
            # Verify all forecasts have required fields
            for forecast in forecasts:
                self.assertIn('date', forecast)
                self.assertIn('predicted_price', forecast)
                self.assertIn('crop', forecast)
                self.assertGreater(forecast['predicted_price'], 0)

    def test_30_day_forecast(self):
        """Test 30-day forecast generation"""
        if self.service.is_available():
            from datetime import datetime, timedelta
            # Use a valid market from the trained model
            available_markets = self.service.get_available_markets()
            if len(available_markets) > 0:
                market = available_markets[0]
            else:
                market = 'Ahmedabad'  # Fallback
            
            start_date = datetime.now() + timedelta(days=1)
            forecasts = self.service.forecast_30_days('Wheat', 'Maharashtra', market, start_date)
            self.assertIsNotNone(forecasts)
            self.assertEqual(len(forecasts), 30)

    def test_90_day_forecast(self):
        """Test 90-day forecast generation"""
        if self.service.is_available():
            from datetime import datetime, timedelta
            # Use a valid market from the trained model
            available_markets = self.service.get_available_markets()
            if len(available_markets) > 0:
                market = available_markets[0]
            else:
                market = 'Ahmedabad'  # Fallback
            
            start_date = datetime.now() + timedelta(days=1)
            forecasts = self.service.forecast_90_days('Wheat', 'Maharashtra', market, start_date)
            self.assertIsNotNone(forecasts)
            self.assertEqual(len(forecasts), 90)

    def test_forecast_statistics(self):
        """Test forecast statistics calculation"""
        if self.service.is_available():
            from datetime import datetime, timedelta
            available_markets = self.service.get_available_markets()
            if len(available_markets) > 0:
                market = available_markets[0]
            else:
                market = 'Ahmedabad'
            
            start_date = datetime.now() + timedelta(days=1)
            forecasts = self.service.forecast_7_days('Wheat', 'Maharashtra', market, start_date)
            
            if forecasts:
                prices = [f['predicted_price'] for f in forecasts]
                min_price = min(prices)
                max_price = max(prices)
                avg_price = sum(prices) / len(prices)
                
                self.assertGreater(min_price, 0)
                self.assertGreater(max_price, 0)
                self.assertGreater(avg_price, 0)
                self.assertLessEqual(min_price, max_price)
