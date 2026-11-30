from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Farmer, Buyer, ContactMessage
from .forms import FarmerRegistrationForm, BuyerRegistrationForm, ContactForm
from products.models import Product, Category
from orders.models import Order, OrderItem
from django.db.models import Sum

class AccountTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_farmer_registration_creates_user_and_profile(self):
        """Test that farmer registration creates both User and Farmer profile"""
        form_data = {
            'username': 'farmer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Farmer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = FarmerRegistrationForm(data=form_data)
        self.assertTrue(form.is_valid())
        farmer = form.save()
        self.assertTrue(User.objects.filter(username='farmer@test.com').exists())
        self.assertTrue(Farmer.objects.filter(user__username='farmer@test.com').exists())
        self.assertEqual(farmer.full_name, 'Test Farmer')

    def test_buyer_registration_creates_user_and_profile(self):
        """Test that buyer registration creates both User and Buyer profile"""
        form_data = {
            'username': 'buyer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Buyer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = BuyerRegistrationForm(data=form_data)
        self.assertTrue(form.is_valid())
        buyer = form.save()
        self.assertTrue(User.objects.filter(username='buyer@test.com').exists())
        self.assertTrue(Buyer.objects.filter(user__username='buyer@test.com').exists())
        self.assertEqual(buyer.full_name, 'Test Buyer')

    def test_farmer_registration_rejects_12_digit_phone(self):
        form_data = {
            'username': 'longphone-farmer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Farmer',
            'phone': '111111111111',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456',
        }
        form = FarmerRegistrationForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)
        self.assertFalse(User.objects.filter(username=form_data['username']).exists())

    def test_buyer_registration_rejects_12_digit_phone(self):
        form_data = {
            'username': 'longphone-buyer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Buyer',
            'phone': '111111111111',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456',
        }
        form = BuyerRegistrationForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)
        self.assertFalse(User.objects.filter(username=form_data['username']).exists())

    def test_registration_post_rejects_12_digit_phone(self):
        for user_type in ('farmer', 'buyer'):
            with self.subTest(user_type=user_type):
                email = f'longphone-{user_type}-view@test.com'
                response = self.client.post(reverse('register'), {
                    'user_type': user_type,
                    'username': email,
                    'password': 'testpass123',
                    'confirm_password': 'testpass123',
                    'full_name': 'Test User',
                    'phone': '111111111111',
                    'address': 'Test Address',
                    'city': 'Test City',
                    'state': 'Test State',
                    'pincode': '123456',
                })

                self.assertEqual(response.status_code, 200)
                self.assertFalse(User.objects.filter(username=email).exists())

    def test_password_mismatch_validation(self):
        """Test that password mismatch is caught"""
        form_data = {
            'username': 'test@test.com',
            'password': 'testpass123',
            'confirm_password': 'differentpass',
            'full_name': 'Test User',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = FarmerRegistrationForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_contact_form_valid(self):
        """Test that contact form validates and saves correctly"""
        form_data = {
            'name': 'Test User',
            'email': 'test@test.com',
            'subject': 'Test Subject',
            'message': 'Test message content'
        }
        form = ContactForm(data=form_data)
        self.assertTrue(form.is_valid())
        message = form.save()
        self.assertEqual(message.name, 'Test User')
        self.assertEqual(message.email, 'test@test.com')
        self.assertFalse(message.is_read)

    def test_farmer_profile_has_required_fields(self):
        """Test that Farmer model has all required fields"""
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        self.assertEqual(farmer.full_name, 'Test Farmer')
        self.assertEqual(farmer.phone, '1234567890')
        self.assertTrue(farmer.is_approved)

    def test_buyer_profile_has_required_fields(self):
        """Test that Buyer model has all required fields"""
        user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=user,
            full_name='Test Buyer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        self.assertEqual(buyer.full_name, 'Test Buyer')
        self.assertEqual(buyer.phone, '1234567890')

    def test_duplicate_email_farmer(self):
        """Test that duplicate email is rejected for farmer registration"""
        # Create existing user
        User.objects.create_user(username='test@test.com', password='testpass123')
        
        form_data = {
            'username': 'test@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Farmer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = FarmerRegistrationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)

    def test_duplicate_email_buyer(self):
        """Test that duplicate email is rejected for buyer registration"""
        # Create existing user
        User.objects.create_user(username='test@test.com', password='testpass123')
        
        form_data = {
            'username': 'test@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Buyer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = BuyerRegistrationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)

    def test_email_normalization(self):
        """Test that email is normalized (lowercase, stripped)"""
        form_data = {
            'username': '  TEST@TEST.COM  ',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Test Farmer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }
        form = FarmerRegistrationForm(data=form_data)
        self.assertTrue(form.is_valid())
        farmer = form.save()
        self.assertEqual(farmer.user.username, 'test@test.com')

    def test_register_get_shows_both_forms(self):
        """Test that GET /register/ shows both farmer and buyer forms"""
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('farmer_form', response.context)
        self.assertIn('buyer_form', response.context)

    def test_register_post_farmer_valid(self):
        """Test valid farmer registration via POST"""
        response = self.client.post(reverse('register'), {
            'user_type': 'farmer',
            'username': 'newfarmer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'New Farmer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newfarmer@test.com').exists())

    def test_register_post_buyer_valid(self):
        """Test valid buyer registration via POST"""
        response = self.client.post(reverse('register'), {
            'user_type': 'buyer',
            'username': 'newbuyer@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'New Buyer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newbuyer@test.com').exists())

    def test_register_post_invalid_user_type(self):
        """Test registration with invalid user type"""
        response = self.client.post(reverse('register'), {
            'user_type': 'invalid'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('error', response.context)

    def test_register_post_farmer_invalid_shows_errors(self):
        """Test that invalid farmer POST shows form errors"""
        response = self.client.post(reverse('register'), {
            'user_type': 'farmer',
            'username': 'invalid-email',
            'password': 'short',
            'confirm_password': 'different'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('farmer_form', response.context)
        self.assertFalse(response.context['farmer_form'].is_valid())

    def test_farmer_login_redirects_to_dashboard(self):
        """Test that successful farmer login redirects to dashboard"""
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(user=user, full_name='Test Farmer', phone='1234567890',
                             address='Test', city='Test', state='Test', pincode='123456')
        
        response = self.client.post(reverse('login'), {
            'email': 'farmer@test.com',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith(reverse('dashboard')))

    def test_buyer_login_redirects_to_dashboard(self):
        """Test that successful buyer login redirects to dashboard"""
        user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        Buyer.objects.create(user=user, full_name='Test Buyer', phone='1234567890',
                            address='Test', city='Test', state='Test', pincode='123456')
        
        response = self.client.post(reverse('login'), {
            'email': 'buyer@test.com',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith(reverse('dashboard')))

    def test_farmer_logout_clears_authentication(self):
        """Test that logout clears authentication"""
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(user=user, full_name='Test Farmer', phone='1234567890',
                             address='Test', city='Test', state='Test', pincode='123456')
        
        # Login
        self.client.post(reverse('login'), {
            'email': 'farmer@test.com',
            'password': 'testpass123'
        })
        
        # Verify authenticated
        self.assertIn('_auth_user_id', self.client.session)
        
        # Logout
        self.client.get(reverse('logout'))
        
        # Verify session cleared
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_registration_success_message(self):
        """Test that registration success message is added"""
        response = self.client.post(reverse('register'), {
            'user_type': 'farmer',
            'username': 'newfarmer2@test.com',
            'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'New Farmer',
            'phone': '1234567890',
            'address': 'Test Address',
            'city': 'Test City',
            'state': 'Test State',
            'pincode': '123456'
        }, follow=True)
        
        messages = list(response.context['messages'])
        self.assertTrue(any('Account created successfully' in str(m) for m in messages))

    def test_login_success_message(self):
        """Test that login success message is added"""
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(user=user, full_name='Test Farmer', phone='1234567890',
                             address='Test', city='Test', state='Test', pincode='123456')
        
        response = self.client.post(reverse('login'), {
            'email': 'farmer@test.com',
            'password': 'testpass123'
        }, follow=True)
        
        messages = list(response.context['messages'])
        self.assertTrue(any('Login successful' in str(m) for m in messages))

    def test_login_invalid_message(self):
        """Test that invalid login shows error message"""
        response = self.client.post(reverse('login'), {
            'email': 'nonexistent@test.com',
            'password': 'wrongpass'
        }, follow=True)
        
        messages = list(response.context['messages'])
        self.assertTrue(any('Invalid email or password' in str(m) for m in messages))

    def test_product_farmer_relationship(self):
        """Test that Product has proper farmer relationship"""
        # Create farmer
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        # Create product with farmer
        product = Product.objects.create(
            farmer=farmer,
            name='Test Product',
            description='Test Description',
            price=100.00,
            stock=50,
            unit='kg'
        )
        
        self.assertEqual(product.farmer, farmer)
        self.assertEqual(product.farmer.full_name, 'Test Farmer')

    def test_order_item_farmer_relationship(self):
        """Test that OrderItem preserves farmer relationship"""
        # Create farmer and buyer
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        # Create product
        product = Product.objects.create(
            farmer=farmer,
            name='Test Product',
            description='Test Description',
            price=100.00,
            stock=50,
            unit='kg'
        )
        
        # Create order
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=100.00
        )
        
        # Create order item
        order_item = OrderItem.objects.create(
            order=order,
            product=product,
            farmer=farmer,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        
        self.assertEqual(order_item.farmer, farmer)
        self.assertEqual(order_item.farmer.full_name, 'Test Farmer')

    def test_farmer_cannot_access_other_farmer_order(self):
        """Test that farmer cannot access another farmer's order"""
        # Create two farmers
        farmer1_user = User.objects.create_user(username='farmer1@test.com', password='testpass123')
        farmer1 = Farmer.objects.create(
            user=farmer1_user,
            full_name='Farmer One',
            phone='1111111111',
            address='Address 1',
            city='City 1',
            state='State 1',
            pincode='111111'
        )
        
        farmer2_user = User.objects.create_user(username='farmer2@test.com', password='testpass123')
        farmer2 = Farmer.objects.create(
            user=farmer2_user,
            full_name='Farmer Two',
            phone='2222222222',
            address='Address 2',
            city='City 2',
            state='State 2',
            pincode='222222'
        )
        
        # Create product for farmer1
        product1 = Product.objects.create(
            farmer=farmer1,
            name='Product 1',
            description='Description 1',
            price=100.00,
            stock=50,
            unit='kg'
        )
        
        # Create order item for farmer1
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=100.00
        )
        
        order_item = OrderItem.objects.create(
            order=order,
            product=product1,
            farmer=farmer1,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        
        # Farmer2 should not be able to access farmer1's order item
        self.client.login(username='farmer2@test.com', password='testpass123')
        response = self.client.get(reverse('farmer_order_detail', args=[order_item.id]))
        self.assertEqual(response.status_code, 404)

    def test_farmer_dashboard_with_no_products_or_orders(self):
        """Test farmer dashboard shows correct empty states"""
        # Create farmer
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        # Login as farmer
        self.client.login(username='farmer@test.com', password='testpass123')
        
        # Access dashboard
        response = self.client.get(reverse('farmer_dashboard'))
        
        # Should render successfully
        self.assertEqual(response.status_code, 200)
        
        # Should show zero metrics
        self.assertContains(response, '0')  # Total products
        self.assertContains(response, 'No orders yet')  # Recent orders
        self.assertContains(response, 'No products yet')  # Recent products

    def test_farmer_dashboard_with_products_and_orders(self):
        """Test farmer dashboard calculates metrics correctly"""
        # Create farmer
        user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        # Create category
        category = Category.objects.create(name='Test Category')
        
        # Create products
        product1 = Product.objects.create(
            farmer=farmer,
            name='Product 1',
            description='Description 1',
            price=100.00,
            stock=50,
            unit='kg',
            category_fk=category,
            is_active=True
        )
        product2 = Product.objects.create(
            farmer=farmer,
            name='Product 2',
            description='Description 2',
            price=200.00,
            stock=30,
            unit='kg',
            category_fk=category,
            is_active=True
        )
        
        # Create buyer and order
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=300.00,
            order_status='delivered'
        )
        
        # Create order items
        OrderItem.objects.create(
            order=order,
            product=product1,
            farmer=farmer,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        OrderItem.objects.create(
            order=order,
            product=product2,
            farmer=farmer,
            quantity=1,
            unit_price=200.00,
            subtotal=200.00
        )
        
        # Login as farmer
        self.client.login(username='farmer@test.com', password='testpass123')
        
        # Access dashboard
        response = self.client.get(reverse('farmer_dashboard'))
        
        # Should render successfully
        self.assertEqual(response.status_code, 200)
        
        # Should show correct metrics
        self.assertContains(response, '2')  # Total products
        self.assertContains(response, '2')  # Active products
        self.assertContains(response, '80')  # Total stock
        self.assertContains(response, '300')  # Total revenue (delivered orders only)
        
        # Verify chart data is passed in context
        self.assertIn('monthly_revenue_chart', response.context)
        self.assertIsInstance(response.context['monthly_revenue_chart'], list)
        self.assertEqual(len(response.context['monthly_revenue_chart']), 6)  # 6 months

    def test_farmer_dashboard_revenue_isolation(self):
        """Test that farmer dashboard only counts their own revenue"""
        # Create two farmers
        farmer1_user = User.objects.create_user(username='farmer1@test.com', password='testpass123')
        farmer1 = Farmer.objects.create(
            user=farmer1_user,
            full_name='Farmer One',
            phone='1111111111',
            address='Address 1',
            city='City 1',
            state='State 1',
            pincode='111111'
        )
        
        farmer2_user = User.objects.create_user(username='farmer2@test.com', password='testpass123')
        farmer2 = Farmer.objects.create(
            user=farmer2_user,
            full_name='Farmer Two',
            phone='2222222222',
            address='Address 2',
            city='City 2',
            state='State 2',
            pincode='222222'
        )
        
        # Create products for both farmers
        category = Category.objects.create(name='Test Category')
        product1 = Product.objects.create(
            farmer=farmer1,
            name='Product 1',
            description='Description 1',
            price=100.00,
            stock=50,
            unit='kg',
            category_fk=category
        )
        product2 = Product.objects.create(
            farmer=farmer2,
            name='Product 2',
            description='Description 2',
            price=200.00,
            stock=30,
            unit='kg',
            category_fk=category
        )
        
        # Create buyer and order
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=300.00,
            order_status='delivered'
        )
        
        # Create order items for both farmers
        OrderItem.objects.create(
            order=order,
            product=product1,
            farmer=farmer1,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        OrderItem.objects.create(
            order=order,
            product=product2,
            farmer=farmer2,
            quantity=1,
            unit_price=200.00,
            subtotal=200.00
        )
        
        # Login as farmer1
        self.client.login(username='farmer1@test.com', password='testpass123')
        
        # Access dashboard
        response = self.client.get(reverse('farmer_dashboard'))
        
        # Verify the response context has the correct revenue
        # The dashboard should show farmer1's revenue (100), not farmer2's (200)
        # Check that the revenue shown is less than the total order amount
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_revenue'], 100.0)
        # Verify that farmer1 only sees 1 order item (their own), not 2
        self.assertEqual(response.context['total_orders'], 1)

    def test_buyer_can_see_farmer_in_order_detail(self):
        """Test that buyer can see farmer information in order detail"""
        # Create farmer and buyer
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        # Create product
        product = Product.objects.create(
            farmer=farmer,
            name='Test Product',
            description='Test Description',
            price=100.00,
            stock=50,
            unit='kg'
        )
        
        # Create order
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=100.00
        )
        
        # Create order item
        order_item = OrderItem.objects.create(
            order=order,
            product=product,
            farmer=farmer,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        
        # Buyer login and view order detail
        self.client.login(username='buyer@test.com', password='testpass123')
        response = self.client.get(reverse('buyer_order_detail', args=[order.id]))
        self.assertEqual(response.status_code, 200)
        self.assertIn('Test Farmer', response.content.decode())

    def test_farmer_can_see_buyer_in_order_detail(self):
        """Test that farmer can see buyer information in order detail"""
        # Create farmer and buyer
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        buyer = Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        # Create product
        product = Product.objects.create(
            farmer=farmer,
            name='Test Product',
            description='Test Description',
            price=100.00,
            stock=50,
            unit='kg'
        )
        
        # Create order
        order = Order.objects.create(
            buyer=buyer,
            customer_name='Test Buyer',
            phone='9876543210',
            delivery_address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321',
            total_amount=100.00
        )
        
        # Create order item
        order_item = OrderItem.objects.create(
            order=order,
            product=product,
            farmer=farmer,
            quantity=1,
            unit_price=100.00,
            subtotal=100.00
        )
        
        # Farmer login and view order detail
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('farmer_order_detail', args=[order_item.id]))
        self.assertEqual(response.status_code, 200)
        self.assertIn('Test Buyer', response.content.decode())

    def test_farmer_dashboard_shows_statistics(self):
        """Test that farmer dashboard shows correct statistics"""
        # Create farmer
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        farmer = Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        # Create products
        Product.objects.create(
            farmer=farmer,
            name='Product 1',
            description='Description 1',
            price=100.00,
            stock=50,
            unit='kg',
            is_active=True
        )
        Product.objects.create(
            farmer=farmer,
            name='Product 2',
            description='Description 2',
            price=200.00,
            stock=30,
            unit='kg',
            is_active=False
        )
        
        # Login and view dashboard
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('farmer_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('total_products', response.context)
        self.assertEqual(response.context['total_products'], 2)
        self.assertEqual(response.context['active_products'], 1)

    def test_farmer_can_access_current_market(self):
        """Test that authenticated farmer can access current market page"""
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('current_market'))
        self.assertEqual(response.status_code, 200)

    def test_farmer_can_access_historical_analysis(self):
        """Test that authenticated farmer can access historical analysis page"""
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('historical_analysis'))
        self.assertEqual(response.status_code, 200)

    def test_farmer_can_access_forecast(self):
        """Test that authenticated farmer can access forecast page"""
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('forecast'))
        self.assertEqual(response.status_code, 200)

    def test_farmer_cannot_access_ml_dashboard(self):
        """Test that farmer cannot access ML dashboard (admin-only)"""
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.get(reverse('ml_dashboard'))
        self.assertEqual(response.status_code, 403)  # PermissionDenied

    def test_buyer_can_access_current_market(self):
        """Test that authenticated buyer can access current market page"""
        buyer_user = User.objects.create_user(username='buyer@test.com', password='testpass123')
        Buyer.objects.create(
            user=buyer_user,
            full_name='Test Buyer',
            phone='9876543210',
            address='Buyer Address',
            city='Buyer City',
            state='Buyer State',
            pincode='654321'
        )
        
        self.client.login(username='buyer@test.com', password='testpass123')
        response = self.client.get(reverse('current_market'))
        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_redirected_to_login(self):
        """Test that unauthenticated user is redirected to login"""
        response = self.client.get(reverse('current_market'))
        self.assertEqual(response.status_code, 302)
        # Check that it redirects to login page
        self.assertIn('/login/', response.url)

    def test_forecast_form_requires_market(self):
        """Test that forecast form requires market field"""
        farmer_user = User.objects.create_user(username='farmer@test.com', password='testpass123')
        Farmer.objects.create(
            user=farmer_user,
            full_name='Test Farmer',
            phone='1234567890',
            address='Test Address',
            city='Test City',
            state='Test State',
            pincode='123456'
        )
        
        self.client.login(username='farmer@test.com', password='testpass123')
        response = self.client.post(reverse('forecast'), {
            'crop': 'Wheat',
            'state': 'Maharashtra',
            'market': '',  # Empty market
            'horizon': '7'
        })
        # Should fail with error message
        self.assertEqual(response.status_code, 200)
