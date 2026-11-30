from django.db import models
from products.models import Product

class PricePrediction(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='predictions')
    predicted_price = models.DecimalField(max_digits=10, decimal_places=2)
    confidence = models.FloatField(null=True, blank=True)
    prediction_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Prediction for {self.product.name}: ₹{self.predicted_price}"

class Recommendation(models.Model):
    base_product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recommendations')
    recommended_product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recommended_for')
    score = models.FloatField(default=0.0)
    reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.base_product.name} -> {self.recommended_product.name} ({self.score})"
