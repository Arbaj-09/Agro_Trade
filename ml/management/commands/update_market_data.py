from django.core.management.base import BaseCommand
from ml.services.current_market import CurrentMarketService
from datetime import datetime


class Command(BaseCommand):
    help = 'Fetch and update current market data from Government of India AGMARKNET API'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force refresh even if cache is valid',
        )
        parser.add_argument(
            '--state',
            type=str,
            help='Filter by state',
        )
        parser.add_argument(
            '--district',
            type=str,
            help='Filter by district',
        )
        parser.add_argument(
            '--commodity',
            type=str,
            help='Filter by commodity',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=100,
            help='Number of records to fetch (default: 100)',
        )

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write("UPDATING CURRENT MARKET DATA")
        self.stdout.write("=" * 60)

        service = CurrentMarketService()

        # Check API key
        if not service.is_api_key_configured():
            self.stdout.write(self.style.ERROR("[ERROR] DATA_GOV_IN_API_KEY environment variable not set"))
            self.stdout.write("[INFO] To configure: set DATA_GOV_IN_API_KEY=your_key_here")
            self.stdout.write("[INFO] Or add to environment variables in your IDE")
            return

        self.stdout.write(self.style.SUCCESS("[SUCCESS] API key configured"))

        # Build filters
        filters = {}
        if options.get('state'):
            filters['state'] = options['state']
        if options.get('district'):
            filters['district'] = options['district']
        if options.get('commodity'):
            filters['commodity'] = options['commodity']

        if filters:
            self.stdout.write(f"[INFO] Filters: {filters}")

        # Fetch data
        self.stdout.write("[INFO] Fetching data from Government of India AGMARKNET API...")
        result = service.get_latest_data(filters=filters, force_refresh=options.get('force', False))

        if result['success']:
            records = result['records']
            self.stdout.write(self.style.SUCCESS(f"[SUCCESS] Fetched {len(records)} records"))
            self.stdout.write(f"[INFO] API Status: {result.get('status', 'N/A')}")
            self.stdout.write(f"[INFO] Total Available: {result.get('total', 'N/A')}")
            self.stdout.write(f"[INFO] Count: {result.get('count', 'N/A')}")
            self.stdout.write(f"[INFO] Transport: {result.get('transport', 'unknown')}")

            # Get latest date
            latest_date = service.get_latest_date()
            if latest_date:
                self.stdout.write(f"[INFO] Latest available date: {latest_date.strftime('%d-%m-%Y')}")

            # Get unique values
            states = set(r.get('state', '') for r in records if r.get('state'))
            commodities = set(r.get('commodity', '') for r in records if r.get('commodity'))
            markets = set(r.get('market', '') for r in records if r.get('market'))

            self.stdout.write(f"[INFO] States: {len(states)}")
            self.stdout.write(f"[INFO] Commodities: {len(commodities)}")
            self.stdout.write(f"[INFO] Markets: {len(markets)}")

            if commodities:
                self.stdout.write(f"[INFO] Commodities: {', '.join(sorted(commodities))}")

            self.stdout.write(f"[INFO] Source: {result.get('source', 'Unknown')}")
            self.stdout.write(f"[INFO] Fetched at: {result.get('fetched_at', 'Unknown')}")

        else:
            self.stdout.write(self.style.ERROR(f"[ERROR] {result.get('error', 'Unknown error')}"))
            self.stdout.write("[INFO] Check API key and try again")

        self.stdout.write("=" * 60)
        self.stdout.write("UPDATE COMPLETE")
        self.stdout.write("=" * 60)
