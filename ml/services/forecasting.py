import joblib
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from sklearn.preprocessing import LabelEncoder
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class ForecastingService:
    """Service for generating future price forecasts using trained ML model"""

    def __init__(self):
        self.model = None
        self.metadata = None
        self.crop_encoder = None
        self.state_encoder = None
        self.market_encoder = None
        self.feature_cols = None
        self._load_model()

    def _load_model(self):
        """Load trained forecasting model and metadata"""
        model_path = settings.BASE_DIR / 'ml' / 'models' / 'forecast_model.joblib'
        metadata_path = settings.BASE_DIR / 'ml' / 'models' / 'forecast_model_metadata.json'

        if not model_path.exists() or not metadata_path.exists():
            return False

        try:
            self.model = joblib.load(model_path)

            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)

            # Initialize encoders
            self.crop_encoder = LabelEncoder()
            self.crop_encoder.classes_ = np.array(self.metadata['encoders']['crop'])

            self.state_encoder = LabelEncoder()
            self.state_encoder.classes_ = np.array(self.metadata['encoders']['state'])

            self.market_encoder = LabelEncoder()
            self.market_encoder.classes_ = np.array(self.metadata['encoders']['market'])

            self.feature_cols = self.metadata['feature_cols']

            return True
        except Exception as e:
            logger.error(f"Error loading forecasting model: {e}")
            return False

    def is_available(self):
        """Check if model is available"""
        return self.model is not None and self.metadata is not None

    def get_available_crops(self):
        """Get list of available crops"""
        if self.metadata:
            return self.metadata['encoders']['crop']
        return []

    def get_available_states(self):
        """Get list of available states"""
        if self.metadata:
            return self.metadata['encoders']['state']
        return []

    def get_available_markets(self):
        """Get list of available markets"""
        if self.metadata:
            return self.metadata['encoders']['market']
        return []

    def get_model_info(self):
        """Get model information"""
        if not self.is_available():
            return None

        return {
            'model_type': self.metadata['selected_model'],
            'training_date': self.metadata['training_date'],
            'dataset_date_range': self.metadata['dataset_date_range'],
            'dataset_records': self.metadata['dataset_records'],
            'train_records': self.metadata['train_records'],
            'test_records': self.metadata['test_records'],
            'test_metrics': self.metadata['test_metrics'],
            'baseline_metrics': self.metadata['baseline_metrics'],
            'feature_list': self.feature_cols
        }

    def create_forecast_features(self, crop, state, market, forecast_date, historical_prices=None):
        """
        Create features for forecasting

        Args:
            crop: Crop name
            state: State name
            market: Market name
            forecast_date: Date to forecast (datetime object)
            historical_prices: Dict of recent historical prices for lag features

        Returns:
            Feature array for prediction
        """
        # Encode categorical features
        try:
            crop_encoded = self.crop_encoder.transform([crop])[0]
            state_encoded = self.state_encoder.transform([state])[0]
            market_encoded = self.market_encoder.transform([market])[0]
        except ValueError as e:
            logger.error(f"Encoding error: {e}")
            return None

        # Date features
        year = forecast_date.year
        month = forecast_date.month
        day = forecast_date.day
        day_of_year = forecast_date.timetuple().tm_yday

        # Lag and rolling features
        # If historical prices provided, use them; otherwise use default values
        if historical_prices:
            lag1 = historical_prices.get('lag1', 0)
            lag7 = historical_prices.get('lag7', 0)
            lag30 = historical_prices.get('lag30', 0)
            rolling_mean7 = historical_prices.get('rolling_mean7', 0)
            rolling_mean30 = historical_prices.get('rolling_mean30', 0)
        else:
            # Use reasonable defaults based on crop averages if no historical data
            # In production, this should fetch actual recent prices
            lag1 = 2000  # Default fallback
            lag7 = 2000
            lag30 = 2000
            rolling_mean7 = 2000
            rolling_mean30 = 2000

        # Feature order must match training
        features = [
            crop_encoded, state_encoded, market_encoded,
            year, month, day, day_of_year,
            lag1, lag7, lag30,
            rolling_mean7, rolling_mean30
        ]

        return np.array([features])

    def forecast(self, crop, state, market, start_date, days=7):
        """
        Generate multi-day forecast

        Args:
            crop: Crop name
            state: State name
            market: Market name
            start_date: Start date for forecast (datetime object)
            days: Number of days to forecast

        Returns:
            List of forecast results with date and predicted price
        """
        if not self.is_available():
            return None

        try:
            # Validate inputs
            if crop not in self.get_available_crops():
                raise ValueError(f"Crop '{crop}' not in trained model")
            if state not in self.get_available_states():
                raise ValueError(f"State '{state}' not in trained model")
            if market not in self.get_available_markets():
                raise ValueError(f"Market '{market}' not in trained model")

            forecasts = []
            current_date = start_date

            # For recursive forecasting, we use previous predictions as lag features
            # This is a simplified approach - in production, fetch actual recent prices
            last_price = 2000  # Default starting point

            for day in range(days):
                # Create features for this date
                historical_prices = {
                    'lag1': last_price,
                    'lag7': last_price,
                    'lag30': last_price,
                    'rolling_mean7': last_price,
                    'rolling_mean30': last_price
                }

                features = self.create_forecast_features(
                    crop, state, market, current_date, historical_prices
                )

                if features is None:
                    break

                # Make prediction
                predicted_price = self.model.predict(features)[0]

                forecasts.append({
                    'date': current_date.strftime('%Y-%m-%d'),
                    'predicted_price': float(predicted_price),
                    'crop': crop,
                    'state': state,
                    'market': market
                })

                # Update last price for next iteration (recursive forecasting)
                last_price = predicted_price
                current_date += timedelta(days=1)

            return forecasts

        except Exception as e:
            logger.error(f"Forecast error: {e}")
            return None

    def forecast_7_days(self, crop, state, market, start_date=None):
        """Generate 7-day forecast"""
        if start_date is None:
            start_date = datetime.now() + timedelta(days=1)
        return self.forecast(crop, state, market, start_date, days=7)

    def forecast_30_days(self, crop, state, market, start_date=None):
        """Generate 30-day forecast"""
        if start_date is None:
            start_date = datetime.now() + timedelta(days=1)
        return self.forecast(crop, state, market, start_date, days=30)

    def forecast_90_days(self, crop, state, market, start_date=None):
        """Generate 90-day forecast"""
        if start_date is None:
            start_date = datetime.now() + timedelta(days=1)
        return self.forecast(crop, state, market, start_date, days=90)
