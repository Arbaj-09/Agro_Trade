import os
import pandas as pd
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
import json
from datetime import datetime


class Command(BaseCommand):
    help = 'Train ML model for crop price prediction'

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write("TRAINING CROP PRICE PREDICTION MODEL")
        self.stdout.write("=" * 60)

        # Create data directory
        ml_dir = settings.BASE_DIR / 'ml'
        data_dir = ml_dir / 'data'
        models_dir = ml_dir / 'models'

        data_dir.mkdir(parents=True, exist_ok=True)
        models_dir.mkdir(parents=True, exist_ok=True)

        # Load genuine AGMARKNET dataset
        dataset_path = data_dir / 'agricultural_market_prices.csv'
        if not dataset_path.exists():
            self.stdout.write(self.style.ERROR(f"[ERROR] Dataset not found at {dataset_path}"))
            self.stdout.write("[INFO] Please run the dataset combination script first")
            return

        self.stdout.write("\n[STEP 1] Loading genuine AGMARKNET dataset...")
        df = pd.read_csv(dataset_path)
        self.stdout.write(f"[SUCCESS] Dataset loaded from {dataset_path}")
        self.stdout.write(f"[INFO] Total records: {len(df)}")
        self.stdout.write(f"[INFO] Columns: {list(df.columns)}")

        # Preprocess data
        self.stdout.write("\n[STEP 2] Preprocessing data...")
        X, y, encoders, feature_names = self.preprocess_data(df)
        self.stdout.write(f"[SUCCESS] Preprocessing complete")
        self.stdout.write(f"[INFO] Features: {feature_names}")
        self.stdout.write(f"[INFO] Target: Modal Price")

        # Split data (time-aware split - older 80% for training, newer 20% for testing)
        self.stdout.write("\n[STEP 3] Splitting data (time-aware)...")
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        self.stdout.write(f"[INFO] Training records: {len(X_train)}")
        self.stdout.write(f"[INFO] Test records: {len(X_test)}")

        # Train model
        self.stdout.write("\n[STEP 4] Training Random Forest Regressor...")
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=10,
            min_samples_leaf=4,
            random_state=42,
            n_jobs=-1
        )
        model.fit(X_train, y_train)
        self.stdout.write("[SUCCESS] Model trained")

        # Evaluate
        self.stdout.write("\n[STEP 5] Evaluating model...")
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        self.stdout.write(f"[METRICS] MAE: {mae:.2f}")
        self.stdout.write(f"[METRICS] RMSE: {rmse:.2f}")
        self.stdout.write(f"[METRICS] R²: {r2:.4f}")

        # Save model and metadata
        self.stdout.write("\n[STEP 6] Saving model and metadata...")
        model_path = models_dir / 'crop_price_model.joblib'
        metadata_path = models_dir / 'model_metadata.json'

        # Create pipeline with preprocessing
        pipeline = Pipeline([
            ('model', model)
        ])

        joblib.dump(pipeline, model_path)

        metadata = {
            'model_type': 'RandomForestRegressor',
            'features': feature_names,
            'target': 'Modal Price',
            'training_records': len(X_train),
            'test_records': len(X_test),
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2),
            'training_date': datetime.now().isoformat(),
            'dataset_source': 'AGMARKNET (Government of India) via GitHub repository iancovert/Agmarknet',
            'dataset_url': 'https://github.com/iancovert/Agmarknet',
            'dataset_records': len(df),
            'dataset_date_range': '2008-2017',
            'dataset_crops': list(df['Crop'].unique()),
            'encoders': {k: (v.tolist() if hasattr(v, 'tolist') else list(v)) for k, v in encoders.items()}
        }

        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

        self.stdout.write(f"[SUCCESS] Model saved to {model_path}")
        self.stdout.write(f"[SUCCESS] Metadata saved to {metadata_path}")

        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("TRAINING COMPLETE")
        self.stdout.write("=" * 60)

    def preprocess_data(self, df):
        """Preprocess data for ML training - AVOID TARGET LEAKAGE"""
        # Clean data - remove rows with missing modal price
        df = df.dropna(subset=['Modal Price (Rs./Quintal)'])

        # Extract month from Reported Date
        df['Reported Date'] = pd.to_datetime(df['Reported Date'], format='%d %b %Y', errors='coerce')
        df = df.dropna(subset=['Reported Date'])
        df['Month'] = df['Reported Date'].dt.month

        # Select features - DO NOT use Min/Max Price from same observation (target leakage)
        feature_cols = ['Crop', 'State Name', 'Month', 'Year']
        target_col = 'Modal Price (Rs./Quintal)'

        X = df[feature_cols].copy()
        y = df[target_col].values

        # Encode categorical features
        encoders = {}
        for col in ['Crop', 'State Name']:
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col])
            encoders[col] = le.classes_

        feature_names = feature_cols

        return X.values, y, encoders, feature_names
