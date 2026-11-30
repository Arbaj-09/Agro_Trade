import joblib
import json
import numpy as np
from sklearn.preprocessing import LabelEncoder
from pathlib import Path
from django.conf import settings


class PricePredictionService:
    """Service for loading trained ML model and making predictions"""

    def __init__(self):
        self.model = None
        self.metadata = None
        self.crop_encoder = None
        self.state_encoder = None
        self._load_model()

    def _load_model(self):
        """Load trained model and metadata"""
        model_path = settings.BASE_DIR / 'ml' / 'models' / 'crop_price_model.joblib'
        metadata_path = settings.BASE_DIR / 'ml' / 'models' / 'model_metadata.json'

        if not model_path.exists() or not metadata_path.exists():
            return False

        try:
            self.model = joblib.load(model_path)

            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)

            # Initialize encoders with saved classes
            self.crop_encoder = LabelEncoder()
            self.crop_encoder.classes_ = np.array(self.metadata['encoders']['Crop'])

            self.state_encoder = LabelEncoder()
            self.state_encoder.classes_ = np.array(self.metadata['encoders']['State Name'])

            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            return False

    def is_available(self):
        """Check if model is available"""
        return self.model is not None and self.metadata is not None

    def get_available_crops(self):
        """Get list of available crops from model metadata"""
        if self.metadata:
            return self.metadata.get('encoders', {}).get('Crop', [])
        return []

    def get_available_states(self):
        """Get list of available states from model metadata"""
        if self.metadata:
            return self.metadata.get('encoders', {}).get('State Name', [])
        return []

    def predict(self, crop, state, month, year):
        """
        Make price prediction using trained model

        Args:
            crop: Crop name (must be in trained model's crop list)
            state: State name (must be in trained model's state list)
            month: Month (1-12)
            year: Year

        Returns:
            Predicted modal price in Rs./Quintal, or None if prediction fails
        """
        if not self.is_available():
            return None

        try:
            # Validate inputs
            if crop not in self.get_available_crops():
                raise ValueError(f"Crop '{crop}' not in trained model. Available: {self.get_available_crops()}")

            if state not in self.get_available_states():
                raise ValueError(f"State '{state}' not in trained model. Available: {self.get_available_states()}")

            if not (1 <= month <= 12):
                raise ValueError("Month must be between 1 and 12")

            if year < 2008 or year > 2030:
                raise ValueError("Year must be between 2008 and 2030")

            # Encode categorical features
            crop_encoded = self.crop_encoder.transform([crop])[0]
            state_encoded = self.state_encoder.transform([state])[0]

            # Prepare input features [crop, state, month, year]
            features = np.array([[crop_encoded, state_encoded, month, year]])

            # Make prediction
            predicted_price = self.model.predict(features)[0]

            return float(predicted_price)

        except Exception as e:
            print(f"Prediction error: {e}")
            return None

    def get_model_info(self):
        """Get model information for display"""
        if not self.is_available():
            return None

        return {
            'model_type': self.metadata.get('model_type'),
            'dataset_source': self.metadata.get('dataset_source'),
            'dataset_records': self.metadata.get('dataset_records'),
            'dataset_date_range': self.metadata.get('dataset_date_range'),
            'dataset_crops': self.metadata.get('dataset_crops'),
            'training_records': self.metadata.get('training_records'),
            'test_records': self.metadata.get('test_records'),
            'mae': self.metadata.get('mae'),
            'rmse': self.metadata.get('rmse'),
            'r2': self.metadata.get('r2'),
            'training_date': self.metadata.get('training_date'),
        }
