from django.test import TestCase, Client
from django.contrib.auth.models import User
from accounts.models import Farmer, Buyer
from products.models import Product, Category
from orders.models import Order, OrderItem

class AdminDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Create admin user
        self.admin_user = User.objects.create_superuser(
            username='admin@test.com',
            password='adminpass123',
            email='admin@test.com'
        )
        # Create regular users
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
        self.buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        self.buyer = Buyer.objects.create(
            user=self.buyer_user,
            full_name='Test Buyer',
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

    def test_admin_dashboard_access_for_admin(self):
        """Test that admin can access dashboard"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/')
        self.assertEqual(response.status_code, 200)

    def test_admin_dashboard_denied_for_non_admin(self):
        """Test that non-admin users cannot access dashboard"""
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get('/admin-dashboard/')
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_admin_dashboard_statistics(self):
        """Test that dashboard returns correct statistics"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Users')
        self.assertContains(response, 'Farmers')
        self.assertContains(response, 'Buyers')
        self.assertContains(response, 'Total Products')
        self.assertContains(response, 'Total Orders')

    def test_admin_dashboard_user_counts(self):
        """Test that user counts are accurate"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/')
        self.assertEqual(response.status_code, 200)
        # Should have 1 farmer and 1 buyer (excluding admin)
        # Total users should be 2 (farmer + buyer)
        self.assertContains(response, '2')  # Total users

    def test_admin_farmers_page(self):
        """Test that admin can access farmers page"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/farmers/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Farmer')

    def test_admin_buyers_page(self):
        """Test that admin can access buyers page"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/buyers/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Buyer')

    def test_admin_products_page(self):
        """Test that admin can access products page"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/products/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tomato')

    def test_admin_orders_page(self):
        """Test that admin can access orders page"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/orders/')
        self.assertEqual(response.status_code, 200)

    def test_admin_categories_page(self):
        """Test that admin can access categories page"""
        self.client.login(username='admin@test.com', password='adminpass123')
        response = self.client.get('/admin-dashboard/categories/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vegetables')

    def test_admin_farmer_denied_for_farmer(self):
        """Test that farmer cannot access admin farmers page"""
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get('/admin-dashboard/farmers/')
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_admin_buyer_denied_for_buyer(self):
        """Test that buyer cannot access admin buyers page"""
        self.client.login(username='buyer@test.com', password='testpass123')
        response = self.client.get('/admin-dashboard/buyers/')
        self.assertEqual(response.status_code, 302)  # Redirect to login
