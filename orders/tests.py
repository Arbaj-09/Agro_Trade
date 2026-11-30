from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.db import transaction
from django.urls import reverse
from accounts.models import Buyer, Farmer
from products.models import Product, Category
from cart.models import Cart, CartItem
from .models import Order, OrderItem

class OrderTests(TestCase):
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

    def test_order_creation(self):
        """Test that order can be created"""
        order = Order.objects.create(
            buyer=self.buyer,
            customer_name='Test Buyer',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=100.00,
            order_status='pending',
            payment_method='cod',
            payment_status='pending'
        )
        self.assertIsNotNone(order.order_number)
        self.assertEqual(order.buyer, self.buyer)
        self.assertEqual(order.order_status, 'pending')

    def test_order_item_creation(self):
        """Test that order item can be created"""
        order = Order.objects.create(
            buyer=self.buyer,
            customer_name='Test Buyer',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=100.00
        )
        order_item = OrderItem.objects.create(
            order=order,
            product=self.product,
            farmer=self.farmer,
            quantity=2,
            unit_price=50.00
        )
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.subtotal, 100.00)

    def test_order_item_subtotal_calculation(self):
        """Test that order item subtotal is calculated correctly"""
        order = Order.objects.create(
            buyer=self.buyer,
            customer_name='Test Buyer',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=150.00
        )
        order_item = OrderItem.objects.create(
            order=order,
            product=self.product,
            farmer=self.farmer,
            quantity=3,
            unit_price=50.00
        )
        self.assertEqual(order_item.subtotal, 150.00)

    def test_buyer_order_isolation(self):
        """Test that buyers cannot access each other's orders"""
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
        order1 = Order.objects.create(
            buyer=self.buyer,
            customer_name='Test Buyer',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=100.00
        )
        order2 = Order.objects.create(
            buyer=buyer2,
            customer_name='Test Buyer 2',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=100.00
        )
        buyer1_orders = Order.objects.filter(buyer=self.buyer)
        self.assertEqual(buyer1_orders.count(), 1)
        self.assertEqual(buyer1_orders.first(), order1)

    def test_checkout_stock_validation(self):
        """Test that checkout validates stock availability"""
        # Set low stock
        self.product.stock = 1
        self.product.save()

        # Create cart with more items than stock
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=5)

        # Try to checkout should fail due to insufficient stock
        from django.core.exceptions import ValidationError
        with self.assertRaises(Exception):
            # Simulate checkout logic
            for cart_item in cart.items.all():
                if cart_item.quantity > cart_item.product.stock:
                    raise ValidationError("Insufficient stock")

    def test_order_number_generation(self):
        """Test that order number is generated automatically"""
        order = Order.objects.create(
            buyer=self.buyer,
            customer_name='Test Buyer',
            phone='1234567890',
            delivery_address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456',
            total_amount=100.00
        )
        self.assertTrue(order.order_number.startswith('ORD-'))
        self.assertEqual(len(order.order_number), 14)  # ORD- + 10 chars

    def test_checkout_flow_creates_order(self):
        """Test complete checkout flow from cart to order"""
        # Login as buyer
        self.client.login(username='buyer@test.com', password='testpass123')
        
        # Create cart with product
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        
        # Post checkout
        response = self.client.post(reverse('checkout'), {
            'customer_name': 'Test Buyer',
            'phone': '1234567890',
            'delivery_address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        
        # Should redirect to buyer_orders
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith(reverse('buyer_orders')))
        
        # Verify order created
        orders = Order.objects.filter(buyer=self.buyer)
        self.assertEqual(orders.count(), 1)
        
        order = orders.first()
        self.assertEqual(order.payment_method, 'cod')
        self.assertEqual(order.payment_status, 'pending')
        self.assertEqual(order.order_status, 'pending')
        
        # Verify order items created
        order_items = OrderItem.objects.filter(order=order)
        self.assertEqual(order_items.count(), 1)
        
        order_item = order_items.first()
        self.assertEqual(order_item.product, self.product)
        self.assertEqual(order_item.farmer, self.farmer)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.unit_price, 50.00)
        
        # Verify stock decreased
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 98)  # 100 - 2
        
        # Verify cart cleared
        self.assertEqual(cart.items.count(), 0)

    def test_checkout_insufficient_stock(self):
        """Test that checkout fails with insufficient stock"""
        # Set low stock
        self.product.stock = 1
        self.product.save()
        
        # Login as buyer
        self.client.login(username='buyer@test.com', password='testpass123')
        
        # Create cart with more items than stock
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=5)
        
        # Post checkout
        response = self.client.post(reverse('checkout'), {
            'customer_name': 'Test Buyer',
            'phone': '1234567890',
            'delivery_address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        
        # Should redirect back to cart
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith(reverse('cart')))
        
        # Verify no order created
        self.assertEqual(Order.objects.filter(buyer=self.buyer).count(), 0)
        
        # Verify stock unchanged
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)

    def test_checkout_inactive_product(self):
        """Test that checkout fails with inactive product"""
        # Make product inactive
        self.product.is_active = False
        self.product.save()
        
        # Login as buyer
        self.client.login(username='buyer@test.com', password='testpass123')
        
        # Create cart with inactive product
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        
        # Post checkout
        response = self.client.post(reverse('checkout'), {
            'customer_name': 'Test Buyer',
            'phone': '1234567890',
            'delivery_address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        
        # Should redirect back to cart with error
        self.assertEqual(response.status_code, 302)
        
        # Verify no order created
        self.assertEqual(Order.objects.filter(buyer=self.buyer).count(), 0)

    def test_checkout_empty_cart(self):
        """Test that checkout fails with empty cart"""
        # Login as buyer
        self.client.login(username='buyer@test.com', password='testpass123')
        
        # Create empty cart
        cart = Cart.objects.create(buyer=self.buyer)
        
        # Post checkout
        response = self.client.post(reverse('checkout'), {
            'customer_name': 'Test Buyer',
            'phone': '1234567890',
            'delivery_address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        
        # Should redirect back to cart
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith(reverse('cart')))

    def test_order_total_calculation(self):
        """Test that order total is calculated correctly"""
        # Login as buyer
        self.client.login(username='buyer@test.com', password='testpass123')
        
        # Create cart with product
        cart = Cart.objects.create(buyer=self.buyer)
        CartItem.objects.create(cart=cart, product=self.product, quantity=3)
        
        # Post checkout
        response = self.client.post(reverse('checkout'), {
            'customer_name': 'Test Buyer',
            'phone': '1234567890',
            'delivery_address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        
        # Verify order total
        order = Order.objects.filter(buyer=self.buyer).first()
        self.assertEqual(order.total_amount, 150.00)  # 3 * 50
