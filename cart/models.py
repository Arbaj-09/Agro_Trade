from django.db import models
from products.models import Product
from accounts.models import Buyer

class Cart(models.Model):
    buyer = models.OneToOneField(Buyer, on_delete=models.CASCADE, related_name='cart', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.buyer.full_name if self.buyer else 'Guest'}"

    def total_price(self):
        return sum(item.total_price() for item in self.items.all())

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['cart', 'product']

    def total_price(self):
        return self.product.price * self.quantity

    @property
    def subtotal(self):
        return self.total_price()

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"