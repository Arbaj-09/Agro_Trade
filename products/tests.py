from django.test import TestCase, Client
from django.contrib.auth.models import User
from accounts.models import Farmer, Buyer
from .models import Product, Category

class ProductTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        self.farmer = Farmer.objects.create(
            user=self.user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        self.category = Category.objects.create(name='Vegetables')

    def test_product_creation(self):
        """Test that product can be created"""
        product = Product.objects.create(
            farmer=self.farmer,
            name='Tomato',
            description='Fresh tomatoes',
            price=50.00,
            stock=100,
            category_fk=self.category,
            is_active=True
        )
        self.assertEqual(product.name, 'Tomato')
        self.assertEqual(product.farmer, self.farmer)
        self.assertEqual(product.price, 50.00)
        self.assertTrue(product.is_active)

    def test_category_creation(self):
        """Test that category can be created"""
        category = Category.objects.create(name='Fruits', description='Fresh fruits')
        self.assertEqual(category.name, 'Fruits')
        self.assertEqual(category.description, 'Fresh fruits')

    def test_product_farmer_ownership(self):
        """Test that product belongs to correct farmer"""
        product = Product.objects.create(
            farmer=self.farmer,
            name='Potato',
            description='Fresh potatoes',
            price=30.00,
            stock=50,
            category_fk=self.category,
            is_active=True
        )
        self.assertEqual(product.farmer, self.farmer)

    def test_product_stock_management(self):
        """Test that product stock can be updated"""
        product = Product.objects.create(
            farmer=self.farmer,
            name='Onion',
            description='Fresh onions',
            price=40.00,
            stock=100,
            category_fk=self.category,
            is_active=True
        )
        product.stock = 50
        product.save()
        self.assertEqual(product.stock, 50)

    def test_product_active_status(self):
        """Test that product active status can be toggled"""
        product = Product.objects.create(
            farmer=self.farmer,
            name='Carrot',
            description='Fresh carrots',
            price=45.00,
            stock=75,
            category_fk=self.category,
            is_active=True
        )
        self.assertTrue(product.is_active)
        product.is_active = False
        product.save()
        self.assertFalse(product.is_active)

    def test_category_uniqueness(self):
        """Test that category names are unique"""
        Category.objects.create(name='Fruits')
        # Try to create duplicate category
        with self.assertRaises(Exception):
            Category.objects.create(name='Fruits')

    def test_product_category_relation(self):
        """Test that product can be associated with category"""
        product = Product.objects.create(
            farmer=self.farmer,
            name='Cabbage',
            description='Fresh cabbage',
            price=35.00,
            stock=60,
            category_fk=self.category,
            is_active=True
        )
        self.assertEqual(product.category_fk, self.category)
        self.assertEqual(product.category_fk.name, 'Vegetables')
