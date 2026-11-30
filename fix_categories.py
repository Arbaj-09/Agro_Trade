import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agrotrade.settings')
django.setup()

from products.models import Product, Category

# Create default categories
default_categories = ['Vegetables', 'Fruits', 'Grains', 'Pulses', 'Spices', 'Oilseeds', 'Other']

for cat_name in default_categories:
    Category.objects.get_or_create(name=cat_name)

print("Categories created successfully")

# Now we need to manually update the products
# First, let's see what categories exist in products
products = Product.objects.all()
print(f"Total products: {products.count()}")

for product in products:
    print(f"Product: {product.name}, Category field value: {product.category}")
