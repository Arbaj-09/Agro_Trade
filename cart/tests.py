from django.test import TestCase, Client
from django.contrib.auth.models import User
from accounts.models import Buyer, Farmer
from products.models import Product, Category
from .models import Cart, CartItem

class CartTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        self.buyer = Buyer.objects.create(
            user=self.user,
            full_name='Test Buyer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        self.farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        self.farmer = Farmer.objects.create(
            user=self.farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        self.category = Category.objects.create(name='Vegetables')
        self.product = Product.objects.create(
            farmer=self.farmer,
            name='Tomato',
            description='Fresh tomatoes',
            price=50.00,
            stock=100,
            category_fk=self.category,
            is_active=True
        )

    def test_cart_creation_for_buyer(self):
        """Test that cart is created for buyer"""
        cart = Cart.objects.get_or_create(buyer=self.buyer)[0]
        self.assertEqual(cart.buyer, self.buyer)

    def test_cart_item_creation(self):
        """Test that cart item can be added"""
        cart = Cart.objects.create(buyer=self.buyer)
        cart_item = CartItem.objects.create(
            cart=cart,
            product=self.product,
            quantity=2
        )
        self.assertEqual(cart_item.quantity, 2)
        self.assertEqual(cart_item.product, self.product)

    def test_cart_item_total_price(self):
        """Test that cart item total price is calculated correctly"""
        cart = Cart.objects.create(buyer=self.buyer)
        cart_item = CartItem.objects.create(
            cart=cart,
            product=self.product,
            quantity=3
        )
        expected_total = self.product.price * 3
        self.assertEqual(cart_item.total_price(), expected_total)

    def test_cart_total_price(self):
        """Test that cart total price is calculated correctly"""
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        expected_total = self.product.price * 2
        self.assertEqual(cart.total_price(), expected_total)

    def test_cart_item_unique_constraint(self):
        """Test that same product cannot be added twice to same cart"""
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        # Try to create duplicate
        with self.assertRaises(Exception):
            CartItem.objects.create(cart=cart, product=self.product, quantity=2)

    def test_cart_buyer_isolation(self):
        """Test that buyers cannot see each other's carts"""
        buyer2_user = User.objects.create_user(username='buyer2@test.com', password='testpass123')
        buyer2 = Buyer.objects.create(
            user=buyer2_user,
            full_name='Test Buyer 2',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        cart1 = Cart.objects.create(buyer=self.buyer)
        cart2 = Cart.objects.create(buyer=buyer2)
        self.assertNotEqual(cart1, cart2)
        self.assertEqual(Cart.objects.filter(buyer=self.buyer).count(), 1)
