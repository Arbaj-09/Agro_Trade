import os
import json
import requests
import subprocess
import platform
from datetime import datetime
from pathlib import Path
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class CurrentMarketService:
    """Service for fetching current market data from Government of India AGMARKNET API"""

    API_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
    API_BASE_URL = "https://api.data.gov.in/resource"
    CACHE_FILE = settings.BASE_DIR / 'ml' / 'data' / 'current_market_cache.json'
    CACHE_EXPIRY_HOURS = 24

    def __init__(self):
        self.api_key = os.environ.get("DATA_GOV_IN_API_KEY")
        self.cache_data = self._load_cache()

    def _load_cache(self):
        """Load cached market data"""
        if self.CACHE_FILE.exists():
            try:
                with open(self.CACHE_FILE, 'r') as f:
                    cache = json.load(f)
                    # Check if cache is still valid
                    cached_at = datetime.fromisoformat(cache.get('fetched_at', ''))
                    if (datetime.now() - cached_at).total_seconds() < self.CACHE_EXPIRY_HOURS * 3600:
                        return cache
            except Exception as e:
                logger.error(f"Error loading cache: {e}")
        return None

    def _save_cache(self, data):
        """Save market data to cache"""
        try:
            self.CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            data['fetched_at'] = datetime.now().isoformat()
            with open(self.CACHE_FILE, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Cache saved to {self.CACHE_FILE}")
        except Exception as e:
            logger.error(f"Error saving cache: {e}")

    def is_api_key_configured(self):
        """Check if API key is configured"""
        return self.api_key is not None and len(self.api_key) > 0

    def _fetch_with_curl(self, url, params):
        """
        Fetch data using curl.exe on Windows as fallback
        This works around Python requests TLS issues on some Windows configurations
        """
        if platform.system() != 'Windows':
            raise RuntimeError("curl fallback only available on Windows")

        try:
            # Build curl command
            # Use subprocess with shell=False for security
            cmd = ['curl.exe', '-sS', '-L', '--connect-timeout', '30', '--max-time', '60', '-G', url]

            # Add parameters as data-urlencode to avoid logging the API key
            for key, value in params.items():
                if key == 'api-key':
                    # Securely pass API key without logging
                    cmd.extend(['--data-urlencode', f'api-key={value}'])
                else:
                    cmd.extend(['--data-urlencode', f'{key}={value}'])

            logger.info("Attempting fetch with curl.exe fallback")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=70  # Slightly longer than curl's max-time
            )

            if result.returncode != 0:
                error_msg = result.stderr[:500] if result.stderr else 'Unknown curl error'
                raise RuntimeError(f"curl failed: {error_msg}")

            # Parse JSON response
            data = json.loads(result.stdout)
            return data

        except subprocess.TimeoutExpired:
            raise requests.exceptions.Timeout("curl request timed out")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON response: {e}")
        except Exception as e:
            raise RuntimeError(f"curl fetch failed: {str(e)}")

    def fetch_current_data(self, filters=None, limit=100):
        """
        Fetch current market data from official API

        Args:
            filters: Dict of filters (e.g., {'state': 'Maharashtra', 'commodity': 'Wheat'})
            limit: Number of records to fetch (max 1000)

        Returns:
            Dict with records and metadata
        """
        if not self.is_api_key_configured():
            return {
                'success': False,
                'error': 'API key not configured. Set DATA_GOV_IN_API_KEY environment variable.',
                'records': []
            }

        # Build API URL and parameters
        url = f"{self.API_BASE_URL}/{self.API_RESOURCE_ID}"
        params = {
            'api-key': self.api_key,
            'format': 'json',
            'limit': min(limit, 1000),
            'offset': 0
        }

        # Add filters
        if filters:
            for key, value in filters.items():
                params[f'filters[{key}]'] = value

        logger.info(f"Fetching data from API with filters: {filters}")

        # Try curl.exe first on Windows (works around TLS issues)
        # Fall back to requests if curl fails or not available
        data = None
        transport_used = None

        if platform.system() == 'Windows':
            try:
                data = self._fetch_with_curl(url, params)
                transport_used = 'curl.exe'
                logger.info("Successfully fetched data using curl.exe")
            except Exception as e:
                logger.warning(f"curl.exe failed: {e}, falling back to requests")
                transport_used = None

        # Fall back to requests if curl failed or not Windows
        if data is None:
            try:
                response = requests.get(url, params=params, timeout=60)
                transport_used = 'requests'

                if response.status_code == 429:
                    return {
                        'success': False,
                        'error': 'API rate limit exceeded. Please try again later.',
                        'records': []
                    }

                response.raise_for_status()
                data = response.json()
                logger.info("Successfully fetched data using requests")

            except requests.exceptions.Timeout:
                return {
                    'success': False,
                    'error': 'API request timed out',
                    'records': []
                }
            except requests.exceptions.RequestException as e:
                return {
                    'success': False,
                    'error': f'API request failed: {str(e)}',
                    'records': []
                }

        # Parse response (common for both transports)
        try:
            # Check response status
            if data.get('status') != 'ok':
                return {
                    'success': False,
                    'error': f'API returned status: {data.get("status", "unknown")}',
                    'records': []
                }

            if 'records' not in data:
                return {
                    'success': False,
                    'error': 'Invalid API response format - no records field',
                    'records': []
                }

            records = data.get('records', [])
            total = data.get('total', len(records))
            count = data.get('count', len(records))

            # Normalize records
            normalized_records = self._normalize_records(records)

            # Save to cache
            cache_data = {
                'source': 'Government of India / AGMARKNET',
                'resource_id': self.API_RESOURCE_ID,
                'status': data.get('status'),
                'total_records': total,
                'count': count,
                'fetched_records': len(normalized_records),
                'records': normalized_records,
                'transport': transport_used
            }
            # Keep the shared cache unfiltered so clearing filters returns the
            # general latest data instead of a previous filtered subset.
            if not filters:
                self._save_cache(cache_data)

            return {
                'success': True,
                'status': data.get('status'),
                'total': total,
                'count': count,
                'records': normalized_records,
                'source': 'Government of India / AGMARKNET',
                'transport': transport_used,
                'fetched_at': datetime.now().isoformat()
            }

        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}',
                'records': []
            }

    def get_cached_data(self):
        """Get cached market data"""
        if self.cache_data:
            return {
                'success': True,
                'records': self.cache_data.get('records', []),
                'source': self.cache_data.get('source', 'Cache'),
                'fetched_at': self.cache_data.get('fetched_at'),
                'is_cached': True,
                'transport': self.cache_data.get('transport', 'cache')
            }
        return {
            'success': False,
            'error': 'No cached data available',
            'records': []
        }

    def get_latest_data(self, filters=None, force_refresh=False):
        """
        Get latest market data (fetch from API or use cache)

        Args:
            filters: Dict of filters
            force_refresh: Force API fetch even if cache is valid

        Returns:
            Dict with records and metadata
        """
        # Filtered requests must reach the API; the shared cache contains only
        # the general feed and may not include the requested commodity/location.
        if filters:
            return self.fetch_current_data(filters)

        if force_refresh or not self.cache_data:
            return self.fetch_current_data(filters)
        else:
            logger.info("Using cached data")
            return self.get_cached_data()

    def _normalize_records(self, records):
        """Normalize API records to consistent format"""
        normalized = []
        for record in records:
            try:
                normalized_record = {
                    'state': record.get('state', ''),
                    'district': record.get('district', ''),
                    'market': record.get('market', ''),
                    'commodity': record.get('commodity', ''),
                    'variety': record.get('variety', ''),
                    'grade': record.get('grade', ''),
                    'arrival_date': record.get('arrival_date', ''),
                    'min_price': self._parse_price(record.get('min_price')),
                    'max_price': self._parse_price(record.get('max_price')),
                    'modal_price': self._parse_price(record.get('modal_price')),
                }
                # Only include records with valid modal price
                if normalized_record['modal_price'] is not None:
                    normalized.append(normalized_record)
            except Exception as e:
                logger.warning(f"Error normalizing record: {e}")
                continue
        return normalized

    def _parse_price(self, price_str):
        """Parse price string to float"""
        if price_str is None or price_str == '':
            return None
        try:
            # Remove any non-numeric characters except decimal point
            cleaned = ''.join(c for c in str(price_str) if c.isdigit() or c == '.')
            if cleaned:
                return float(cleaned)
        except Exception as e:
            logger.warning(f"Error parsing price '{price_str}': {e}")
        return None

    def get_latest_date(self):
        """Get the latest date available in cached data"""
        if self.cache_data and 'records' in self.cache_data:
            dates = []
            for record in self.cache_data['records']:
                date_str = record.get('arrival_date', '')
                if date_str:
                    try:
                        # Parse DD/MM/YYYY format
                        parts = date_str.split('/')
                        if len(parts) == 3:
                            day, month, year = parts
                            dates.append(datetime(int(year), int(month), int(day)))
                    except:
                        continue
            if dates:
                return max(dates)
        return None

    def filter_records(self, records, filters):
        """Filter records by criteria"""
        filtered = records
        for key, value in filters.items():
            if key in ['state', 'district', 'market', 'commodity', 'variety']:
                filtered = [r for r in filtered if r.get(key, '').lower() == value.lower()]
        return filtered
