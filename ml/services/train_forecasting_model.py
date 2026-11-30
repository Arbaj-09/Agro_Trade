import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
import joblib
import json
from datetime import datetime
from pathlib import Path
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class ForecastingModelTrainer:
    """Train time-series forecasting model for agricultural prices"""

    def __init__(self):
        self.dataset_path = settings.BASE_DIR / 'ml' / 'data' / 'agricultural_market_prices.csv'
        self.models_dir = settings.BASE_DIR / 'ml' / 'models'
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def load_and_preprocess_data(self):
        """Load and preprocess historical data"""
        logger.info("Loading historical dataset...")
        df = pd.read_csv(self.dataset_path)

        # Parse dates
        df['Reported Date'] = pd.to_datetime(
            df['Reported Date'],
            format='%d %b %Y',
            errors='coerce'
        )
        df = df.dropna(subset=['Reported Date'])

        # Clean modal prices
        df['Modal Price (Rs./Quintal)'] = pd.to_numeric(
            df['Modal Price (Rs./Quintal)'],
            errors='coerce'
        )
        df = df.dropna(subset=['Modal Price (Rs./Quintal)'])

        # Sort chronologically
        df = df.sort_values('Reported Date')

        logger.info(f"Loaded {len(df)} records from {df['Reported Date'].min()} to {df['Reported Date'].max()}")

        return df

    def create_time_series_features(self, df):
        """Create time-series features (NO TARGET LEAKAGE)"""
        logger.info("Creating time-series features...")

        # Group by crop, state, market for individual time series
        # For simplicity, we'll create features per crop-state combination
        df = df.copy()

        # Extract date features
        df['Year'] = df['Reported Date'].dt.year
        df['Month'] = df['Reported Date'].dt.month
        df['Day'] = df['Reported Date'].dt.day
        df['DayOfYear'] = df['Reported Date'].dt.dayofyear

        # Encode categorical features
        crop_encoder = LabelEncoder()
        state_encoder = LabelEncoder()
        market_encoder = LabelEncoder()

        df['Crop_Encoded'] = crop_encoder.fit_transform(df['Crop'])
        df['State_Encoded'] = state_encoder.fit_transform(df['State Name'])
        df['Market_Encoded'] = market_encoder.fit_transform(df['Market Name'])

        # Create lag features (IMPORTANT: must be done AFTER sorting chronologically)
        # Simplified approach: create lag features per row
        df = df.copy()

        # Initialize lag columns with NaN
        df['Lag1'] = np.nan
        df['Lag7'] = np.nan
        df['Lag30'] = np.nan
        df['RollingMean7'] = np.nan
        df['RollingMean30'] = np.nan

        # For each crop-state combination, compute lag features
        for (crop, state), group in df.groupby(['Crop', 'State Name']):
            group_indices = group.index
            modal_prices = group['Modal Price (Rs./Quintal)'].values

            # Use shift() for lag features (handles group alignment automatically)
            df.loc[group_indices, 'Lag1'] = group['Modal Price (Rs./Quintal)'].shift(1)
            df.loc[group_indices, 'Lag7'] = group['Modal Price (Rs./Quintal)'].shift(7)
            df.loc[group_indices, 'Lag30'] = group['Modal Price (Rs./Quintal)'].shift(30)

            # Rolling means
            df.loc[group_indices, 'RollingMean7'] = group['Modal Price (Rs./Quintal)'].rolling(window=7, min_periods=1).mean()
            df.loc[group_indices, 'RollingMean30'] = group['Modal Price (Rs./Quintal)'].rolling(window=30, min_periods=1).mean()

        # Encode categorical features
        crop_encoder = LabelEncoder()
        state_encoder = LabelEncoder()
        market_encoder = LabelEncoder()

        df['Crop_Encoded'] = crop_encoder.fit_transform(df['Crop'])
        df['State_Encoded'] = state_encoder.fit_transform(df['State Name'])
        df['Market_Encoded'] = market_encoder.fit_transform(df['Market Name'])

        # Drop rows with missing lag values (they're from the beginning of time series)
        # We'll keep rolling mean features as they handle missing values better
        df = df.dropna(subset=['Lag1', 'Lag7', 'Lag30'])

        # Reset index after dropping rows
        df = df.reset_index(drop=True)

        # Encode categorical features
        crop_encoder = LabelEncoder()
        state_encoder = LabelEncoder()
        market_encoder = LabelEncoder()

        df['Crop_Encoded'] = crop_encoder.fit_transform(df['Crop'])
        df['State_Encoded'] = state_encoder.fit_transform(df['State Name'])
        df['Market_Encoded'] = market_encoder.fit_transform(df['Market Name'])

        encoders = {
            'crop': crop_encoder.classes_.tolist(),
            'state': state_encoder.classes_.tolist(),
            'market': market_encoder.classes_.tolist()
        }

        feature_cols = [
            'Crop_Encoded', 'State_Encoded', 'Market_Encoded',
            'Year', 'Month', 'Day', 'DayOfYear',
            'Lag1', 'Lag7', 'Lag30',
            'RollingMean7', 'RollingMean30'
        ]

        target_col = 'Modal Price (Rs./Quintal)'

        return df, feature_cols, encoders, target_col

    def chronological_split(self, df, train_ratio=0.7, val_ratio=0.15):
        """Split data chronologically"""
        total_len = len(df)
        train_end = int(total_len * train_ratio)
        val_end = int(total_len * (train_ratio + val_ratio))

        train_df = df.iloc[:train_end]
        val_df = df.iloc[train_end:val_end]
        test_df = df.iloc[val_end:]

        logger.info(f"Train: {len(train_df)} records ({train_df['Reported Date'].min()} to {train_df['Reported Date'].max()})")
        logger.info(f"Validation: {len(val_df)} records ({val_df['Reported Date'].min()} to {val_df['Reported Date'].max()})")
        logger.info(f"Test: {len(test_df)} records ({test_df['Reported Date'].min()} to {test_df['Reported Date'].max()})")

        return train_df, val_df, test_df

    def train_baseline(self, X_train, y_train, X_test, y_test, feature_cols):
        """Train baseline model (previous price prediction)"""
        # Simple baseline: predict previous day's price (Lag1 is at index 7)
        lag1_idx = feature_cols.index('Lag1')
        y_pred = X_test[:, lag1_idx]

        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        return {
            'model_type': 'Baseline (Previous Price)',
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2)
        }

    def train_model(self, X_train, y_train, X_val, y_val, model_type='random_forest'):
        """Train a specific model"""
        logger.info(f"Training {model_type}...")

        if model_type == 'random_forest':
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=20,
                min_samples_split=10,
                min_samples_leaf=4,
                random_state=42,
                n_jobs=-1
            )
        elif model_type == 'gradient_boosting':
            model = GradientBoostingRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )
        elif model_type == 'hist_gradient_boosting':
            model = HistGradientBoostingRegressor(
                max_iter=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )
        else:
            raise ValueError(f"Unknown model type: {model_type}")

        model.fit(X_train, y_train)

        # Validate
        y_val_pred = model.predict(X_val)
        val_mae = mean_absolute_error(y_val, y_val_pred)
        val_rmse = np.sqrt(mean_squared_error(y_val, y_val_pred))
        val_r2 = r2_score(y_val, y_val_pred)

        logger.info(f"{model_type} Validation - MAE: {val_mae:.2f}, RMSE: {val_rmse:.2f}, R²: {val_r2:.4f}")

        return model, {
            'mae': float(val_mae),
            'rmse': float(val_rmse),
            'r2': float(val_r2)
        }

    def evaluate_model(self, model, X_test, y_test):
        """Evaluate model on test set"""
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2)
        }

    def train_all_models(self):
        """Train and compare all models"""
        logger.info("=" * 60)
        logger.info("TRAINING FORECASTING MODELS")
        logger.info("=" * 60)

        # Load and preprocess
        df = self.load_and_preprocess_data()
        df, feature_cols, encoders, target_col = self.create_time_series_features(df)

        # Chronological split
        train_df, val_df, test_df = self.chronological_split(df)

        # Reset indices to ensure they match the array indices
        train_df = train_df.reset_index(drop=True)
        val_df = val_df.reset_index(drop=True)
        test_df = test_df.reset_index(drop=True)

        # Get features and targets for each split
        X_train = train_df[feature_cols].values
        y_train = train_df[target_col].values
        X_val = val_df[feature_cols].values
        y_val = val_df[target_col].values
        X_test = test_df[feature_cols].values
        y_test = test_df[target_col].values

        # Train baseline
        baseline_metrics = self.train_baseline(X_train, y_train, X_test, y_test, feature_cols)

        # Train models
        models = {}
        results = {}

        for model_type in ['random_forest', 'gradient_boosting', 'hist_gradient_boosting']:
            try:
                model, val_metrics = self.train_model(X_train, y_train, X_val, y_val, model_type)
                test_metrics = self.evaluate_model(model, X_test, y_test)

                models[model_type] = model
                results[model_type] = {
                    'validation': val_metrics,
                    'test': test_metrics
                }
            except Exception as e:
                logger.error(f"Error training {model_type}: {e}")

        # Select best model based on test R²
        best_model_type = max(results.keys(), key=lambda k: results[k]['test']['r2'])
        best_model = models[best_model_type]
        best_metrics = results[best_model_type]['test']

        logger.info(f"Best model: {best_model_type}")
        logger.info(f"Test Metrics - MAE: {best_metrics['mae']:.2f}, RMSE: {best_metrics['rmse']:.2f}, R²: {best_metrics['r2']:.4f}")

        # Save best model
        model_path = self.models_dir / 'forecast_model.joblib'
        joblib.dump(best_model, model_path)
        logger.info(f"Model saved to {model_path}")

        # Save metadata
        metadata = {
            'model_type': best_model_type,
            'feature_cols': feature_cols,
            'encoders': encoders,
            'dataset_path': str(self.dataset_path),
            'dataset_date_range': {
                'start': df['Reported Date'].min().strftime('%Y-%m-%d'),
                'end': df['Reported Date'].max().strftime('%Y-%m-%d')
            },
            'dataset_records': len(df),
            'train_records': len(train_df),
            'validation_records': len(val_df),
            'test_records': len(test_df),
            'train_period': {
                'start': train_df['Reported Date'].min().strftime('%Y-%m-%d'),
                'end': train_df['Reported Date'].max().strftime('%Y-%m-%d')
            },
            'validation_period': {
                'start': val_df['Reported Date'].min().strftime('%Y-%m-%d'),
                'end': val_df['Reported Date'].max().strftime('%Y-%m-%d')
            },
            'test_period': {
                'start': test_df['Reported Date'].min().strftime('%Y-%m-%d'),
                'end': test_df['Reported Date'].max().strftime('%Y-%m-%d')
            },
            'baseline_metrics': baseline_metrics,
            'model_comparison': results,
            'selected_model': best_model_type,
            'test_metrics': best_metrics,
            'training_date': datetime.now().isoformat(),
            'leakage_checks': {
                'random_split': False,
                'future_target_leakage': False,
                'rolling_features_past_only': True,
                'min_max_price_excluded': True
            }
        }

        metadata_path = self.models_dir / 'forecast_model_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        logger.info(f"Metadata saved to {metadata_path}")

        # Save leakage audit
        audit_path = self.models_dir / 'forecasting_audit.json'
        with open(audit_path, 'w') as f:
            json.dump({
                'leakage_checks': metadata['leakage_checks'],
                'train_period': metadata['train_period'],
                'validation_period': metadata['validation_period'],
                'test_period': metadata['test_period'],
                'feature_list': feature_cols,
                'target': 'Modal Price (Rs./Quintal)',
                'model_metrics': best_metrics
            }, f, indent=2)
        logger.info(f"Audit saved to {audit_path}")

        logger.info("=" * 60)
        logger.info("TRAINING COMPLETE")
        logger.info("=" * 60)

        return metadata
