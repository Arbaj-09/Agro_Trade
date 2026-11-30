from django.core.management.base import BaseCommand
from ml.services.train_forecasting_model import ForecastingModelTrainer


class Command(BaseCommand):
    help = 'Train time-series forecasting model for agricultural price prediction'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force retraining even if model exists',
        )

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write("TRAINING TIME-SERIES FORECASTING MODEL")
        self.stdout.write("=" * 60)

        trainer = ForecastingModelTrainer()

        try:
            metadata = trainer.train_all_models()

            self.stdout.write(self.style.SUCCESS("[SUCCESS] Model training complete"))
            self.stdout.write(f"[INFO] Selected model: {metadata['selected_model']}")
            self.stdout.write(f"[INFO] Test MAE: {metadata['test_metrics']['mae']:.2f}")
            self.stdout.write(f"[INFO] Test RMSE: {metadata['test_metrics']['rmse']:.2f}")
            self.stdout.write(f"[INFO] Test R²: {metadata['test_metrics']['r2']:.4f}")
            self.stdout.write(f"[INFO] Baseline R²: {metadata['baseline_metrics']['r2']:.4f}")
            self.stdout.write(f"[INFO] Training period: {metadata['train_period']['start']} to {metadata['train_period']['end']}")
            self.stdout.write(f"[INFO] Test period: {metadata['test_period']['start']} to {metadata['test_period']['end']}")
            self.stdout.write(f"[INFO] Dataset records: {metadata['dataset_records']}")
            self.stdout.write(f"[INFO] Feature list: {', '.join(metadata['feature_cols'])}")

            # Show model comparison
            self.stdout.write("\n[INFO] Model Comparison:")
            for model_type, results in metadata['model_comparison'].items():
                test_mae = results['test']['mae']
                test_r2 = results['test']['r2']
                self.stdout.write(f"  {model_type}: MAE={test_mae:.2f}, R²={test_r2:.4f}")

            self.stdout.write("=" * 60)
            self.stdout.write("TRAINING COMPLETE")
            self.stdout.write("=" * 60)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"[ERROR] Training failed: {str(e)}"))
            raise
