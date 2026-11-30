from django.db import models
from accounts.models import Farmer

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'Categories'

class Product(models.Model):
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='products', null=True, blank=True)
    category = models.CharField(max_length=100, blank=True, null=True)
    category_fk = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    stock = models.PositiveIntegerField(default=0)
    unit = models.CharField(max_length=20, default='kg')
    image = models.ImageField(upload_to='products/')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def category_display(self):
        if self.category_fk_id:
            return self.category_fk.name
        value = (self.category or '').strip()
        aliases = {
            'vegetable': 'Vegetables', 'vegetables': 'Vegetables',
            'grain': 'Grains', 'grains': 'Grains',
            'fruit': 'Fruits', 'fruits': 'Fruits',
        }
        return aliases.get(value.casefold(), value.title()) if value else 'Uncategorized'
