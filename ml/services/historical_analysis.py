import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class HistoricalAnalysisService:
    """Service for historical market price analysis"""

    def __init__(self):
        self.dataset_path = settings.BASE_DIR / 'ml' / 'data' / 'agricultural_market_prices.csv'
        self.df = None
        self._load_data()

    def _load_data(self):
        """Load historical dataset"""
        if self.dataset_path.exists():
            try:
                self.df = pd.read_csv(self.dataset_path)
                # Parse dates
                self.df['Reported Date'] = pd.to_datetime(
                    self.df['Reported Date'],
                    format='%d %b %Y',
                    errors='coerce'
                )
                # Remove rows with invalid dates
                self.df = self.df.dropna(subset=['Reported Date'])
                logger.info(f"Loaded {len(self.df)} historical records")
            except Exception as e:
                logger.error(f"Error loading historical data: {e}")
                self.df = None

    def get_date_range(self):
        """Get available date range"""
        if self.df is None or len(self.df) == 0:
            return None, None
        return self.df['Reported Date'].min(), self.df['Reported Date'].max()

    def filter_data(self, crop=None, state=None, market=None, start_date=None, end_date=None):
        """Filter historical data by criteria"""
        if self.df is None:
            return pd.DataFrame()

        filtered = self.df.copy()

        if crop:
            filtered = filtered[filtered['Crop'].str.strip() == crop.strip()]
        if state:
            filtered = filtered[filtered['State Name'].str.strip() == state.strip()]
        if market:
            filtered = filtered[filtered['Market Name'].str.strip() == market.strip()]

        if start_date:
            filtered = filtered[filtered['Reported Date'] >= pd.to_datetime(start_date)]
        if end_date:
            filtered = filtered[filtered['Reported Date'] <= pd.to_datetime(end_date)]

        return filtered

    def get_available_crops(self):
        """Get list of available crops"""
        if self.df is None:
            return []
        return sorted(self.df['Crop'].unique().tolist())

    def get_available_states(self):
        """Get list of available states"""
        if self.df is None:
            return []
        return sorted(self.df['State Name'].unique().tolist())

    def get_available_markets(self, state=None):
        """Get list of available markets"""
        if self.df is None:
            return []
        if state:
            markets = self.df[self.df['State Name'] == state]['Market Name'].unique()
        else:
            markets = self.df['Market Name'].unique()
        return sorted(markets.tolist())

    def calculate_statistics(self, crop, state=None, market=None, start_date=None, end_date=None):
        """Calculate price statistics for a given crop"""
        filtered = self.filter_data(crop, state, market, start_date, end_date)

        if len(filtered) == 0:
            return None

        # Clean modal prices
        modal_prices = pd.to_numeric(filtered['Modal Price (Rs./Quintal)'], errors='coerce')
        modal_prices = modal_prices.dropna()

        if len(modal_prices) == 0:
            return None

        return {
            'count': len(modal_prices),
            'min_price': float(modal_prices.min()),
            'max_price': float(modal_prices.max()),
            'avg_price': float(modal_prices.mean()),
            'median_price': float(modal_prices.median()),
            'std_price': float(modal_prices.std()),
            'earliest_date': filtered['Reported Date'].min().strftime('%Y-%m-%d'),
            'latest_date': filtered['Reported Date'].max().strftime('%Y-%m-%d'),
        }

    def calculate_trend(self, crop, state=None, market=None, start_date=None, end_date=None, days=30):
        """
        Calculate price trend over specified date range

        Args:
            crop: Crop name (required)
            state: State name (optional)
            market: Market name (optional)
            start_date: Start date string YYYY-MM-DD (optional, overrides days)
            end_date: End date string YYYY-MM-DD (optional)
            days: Number of days to look back if start_date not provided (default 30)

        Returns:
            Dict with trend statistics or None if insufficient data
        """
        if self.df is None:
            return None

        # Determine date range
        if end_date:
            end_date_dt = pd.to_datetime(end_date)
        else:
            end_date_dt = self.df['Reported Date'].max()

        if start_date:
            start_date_dt = pd.to_datetime(start_date)
        else:
            start_date_dt = end_date_dt - timedelta(days=days)

        # Validate date range
        if start_date_dt > end_date_dt:
            return {
                'error': 'Start date cannot be after end date',
                'start_date': start_date_dt.strftime('%Y-%m-%d'),
                'end_date': end_date_dt.strftime('%Y-%m-%d')
            }

        filtered = self.filter_data(crop, state, market, start_date_dt, end_date_dt)

        if len(filtered) == 0:
            return {
                'error': 'No data available for the selected filters and date range',
                'start_date': start_date_dt.strftime('%Y-%m-%d'),
                'end_date': end_date_dt.strftime('%Y-%m-%d'),
                'observation_count': 0
            }

        # Sort by date
        filtered = filtered.sort_values('Reported Date')

        # Get modal prices
        filtered['modal_price'] = pd.to_numeric(
            filtered['Modal Price (Rs./Quintal)'],
            errors='coerce'
        )
        filtered = filtered.dropna(subset=['modal_price'])

        if len(filtered) == 0:
            return {
                'error': 'No valid price data available',
                'start_date': start_date_dt.strftime('%Y-%m-%d'),
                'end_date': end_date_dt.strftime('%Y-%m-%d'),
                'observation_count': 0
            }

        # Calculate daily averages
        daily_avg = filtered.groupby('Reported Date')['modal_price'].mean().reset_index()
        daily_avg = daily_avg.sort_values('Reported Date')

        # Calculate trend only if we have at least 2 distinct dates
        if len(daily_avg) >= 2:
            latest_price = daily_avg.iloc[-1]['modal_price']
            previous_price = daily_avg.iloc[0]['modal_price']
            price_change = latest_price - previous_price
            percentage_change = (price_change / previous_price) * 100 if previous_price != 0 else 0

            actual_start_date = daily_avg.iloc[0]['Reported Date']
            actual_end_date = daily_avg.iloc[-1]['Reported Date']
            actual_days = (actual_end_date - actual_start_date).days

            return {
                'start_date': actual_start_date.strftime('%Y-%m-%d'),
                'end_date': actual_end_date.strftime('%Y-%m-%d'),
                'requested_start_date': start_date_dt.strftime('%Y-%m-%d'),
                'requested_end_date': end_date_dt.strftime('%Y-%m-%d'),
                'start_price': float(previous_price),
                'end_price': float(latest_price),
                'price_change': float(price_change),
                'percentage_change': float(percentage_change),
                'observation_count': len(daily_avg),
                'actual_days_covered': actual_days,
                'source': 'Historical AGMARKNET Dataset',
                'daily_data': [
                    {
                        'date': row['Reported Date'].strftime('%Y-%m-%d'),
                        'price': float(row['modal_price'])
                    }
                    for _, row in daily_avg.iterrows()
                ]
            }
        else:
            return {
                'error': f'Insufficient data for trend calculation (only {len(daily_avg)} distinct date(s) available)',
                'start_date': start_date_dt.strftime('%Y-%m-%d'),
                'end_date': end_date_dt.strftime('%Y-%m-%d'),
                'observation_count': len(daily_avg),
                'source': 'Historical AGMARKNET Dataset'
            }

    def get_yearly_trend(self, crop, state=None, market=None, start_date=None, end_date=None):
        """
        Calculate yearly price trend with optional date range filter

        Args:
            crop: Crop name (required)
            state: State name (optional)
            market: Market name (optional)
            start_date: Start date string YYYY-MM-DD (optional)
            end_date: End date string YYYY-MM-DD (optional)

        Returns:
            List of yearly averages or None if no data
        """
        if self.df is None:
            return None

        filtered = self.filter_data(crop, state, market, start_date, end_date)

        if len(filtered) == 0:
            return None

        # Extract year
        filtered['year'] = filtered['Reported Date'].dt.year

        # Clean modal prices
        filtered['modal_price'] = pd.to_numeric(
            filtered['Modal Price (Rs./Quintal)'],
            errors='coerce'
        )
        filtered = filtered.dropna(subset=['modal_price'])

        if len(filtered) == 0:
            return None

        # Calculate yearly averages
        yearly_avg = filtered.groupby('year')['modal_price'].agg(['mean', 'count']).reset_index()
        yearly_avg = yearly_avg.sort_values('year')

        return [
            {
                'year': int(row['year']),
                'avg_price': float(row['mean']),
                'observation_count': int(row['count'])
            }
            for _, row in yearly_avg.iterrows()
        ]

    def get_monthly_trend(self, crop, state=None, market=None, start_date=None, end_date=None, year=None):
        """
        Calculate monthly price trend with optional date range filter

        Args:
            crop: Crop name (required)
            state: State name (optional)
            market: Market name (optional)
            start_date: Start date string YYYY-MM-DD (optional)
            end_date: End date string YYYY-MM-DD (optional)
            year: Specific year to filter (optional, overrides date range)

        Returns:
            List of monthly averages or None if no data
        """
        if self.df is None:
            return None

        filtered = self.filter_data(crop, state, market, start_date, end_date)

        if year:
            filtered = filtered[filtered['Reported Date'].dt.year == year]

        if len(filtered) == 0:
            return None

        # Extract year-month
        filtered['year_month'] = filtered['Reported Date'].dt.to_period('M')

        # Clean modal prices
        filtered['modal_price'] = pd.to_numeric(
            filtered['Modal Price (Rs./Quintal)'],
            errors='coerce'
        )
        filtered = filtered.dropna(subset=['modal_price'])

        if len(filtered) == 0:
            return None

        # Calculate monthly averages
        monthly_avg = filtered.groupby('year_month')['modal_price'].agg(['mean', 'count']).reset_index()
        monthly_avg = monthly_avg.sort_values('year_month')

        return [
            {
                'month': str(row['year_month']),
                'avg_price': float(row['mean']),
                'observation_count': int(row['count'])
            }
            for _, row in monthly_avg.iterrows()
        ]

    def calculate_trend_from_current_data(self, records, start_date=None, end_date=None):
        """
        Calculate price trend from current market API records

        Args:
            records: List of current market API records
            start_date: Start date string YYYY-MM-DD (optional)
            end_date: End date string YYYY-MM-DD (optional)

        Returns:
            Dict with trend statistics or error message
        """
        if not records:
            return {
                'error': 'No current market observations available',
                'observation_count': 0,
                'source': 'Current Market API'
            }

        # Parse dates from records (DD/MM/YYYY format)
        parsed_records = []
        for record in records:
            arrival_date_str = record.get('arrival_date', '')
            if arrival_date_str:
                try:
                    parts = arrival_date_str.split('/')
                    if len(parts) == 3:
                        day, month, year = parts
                        record_date = datetime(int(year), int(month), int(day))
                        modal_price = record.get('modal_price')
                        if modal_price is not None:
                            parsed_records.append({
                                'date': record_date,
                                'price': float(modal_price),
                                'state': record.get('state', ''),
                                'district': record.get('district', ''),
                                'market': record.get('market', '')
                            })
                except:
                    continue

        if not parsed_records:
            return {
                'error': 'No valid current market observations with dates',
                'observation_count': 0,
                'source': 'Current Market API'
            }

        # Convert to DataFrame for easier grouping
        df = pd.DataFrame(parsed_records)

        # Filter by date range if provided
        if start_date:
            start_dt = pd.to_datetime(start_date)
            df = df[df['date'] >= start_dt]
        if end_date:
            end_dt = pd.to_datetime(end_date)
            df = df[df['date'] <= end_dt]

        if len(df) == 0:
            return {
                'error': 'No current market observations in the requested date range',
                'observation_count': 0,
                'source': 'Current Market API'
            }

        # Group by date and calculate daily average modal price
        daily_avg = df.groupby('date')['price'].agg(['mean', 'count']).reset_index()
        daily_avg = daily_avg.sort_values('date')

        distinct_dates = len(daily_avg)

        if distinct_dates == 1:
            # Only one observation date - cannot calculate trend
            single_date = daily_avg.iloc[0]['date']
            return {
                'error': f'Current market observations are available for {single_date.strftime("%d %b %Y")}. Only one observation date is available, so a date-to-date price change cannot be calculated.',
                'observation_count': distinct_dates,
                'record_count': len(df),
                'single_date': single_date.strftime('%Y-%m-%d'),
                'single_avg_price': float(daily_avg.iloc[0]['mean']),
                'source': 'Current Market API'
            }

        if distinct_dates >= 2:
            # Calculate trend from first to last date
            first_price = daily_avg.iloc[0]['mean']
            last_price = daily_avg.iloc[-1]['mean']
            price_change = last_price - first_price
            percentage_change = (price_change / first_price) * 100 if first_price != 0 else 0

            first_date = daily_avg.iloc[0]['date']
            last_date = daily_avg.iloc[-1]['date']
            actual_days = (last_date - first_date).days

            return {
                'start_date': first_date.strftime('%Y-%m-%d'),
                'end_date': last_date.strftime('%Y-%m-%d'),
                'requested_start_date': start_date,
                'requested_end_date': end_date,
                'start_price': float(first_price),
                'end_price': float(last_price),
                'price_change': float(price_change),
                'percentage_change': float(percentage_change),
                'observation_count': distinct_dates,
                'record_count': len(df),
                'actual_days_covered': actual_days,
                'source': 'Current Market API',
                'aggregation_method': 'Daily average modal price across all matching markets',
                'daily_data': [
                    {
                        'date': row['date'].strftime('%Y-%m-%d'),
                        'price': float(row['mean']),
                        'count': int(row['count'])
                    }
                    for _, row in daily_avg.iterrows()
                ]
            }

        return {
            'error': 'Insufficient data for trend calculation',
            'observation_count': distinct_dates,
            'source': 'Current Market API'
        }
