"""
Tests for the users app.

Includes:
- Authentication tests
- User registration tests
- Multi-tenant user isolation
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django_tenants.utils import tenant_context, schema_context
from rest_framework.test import APIClient
from rest_framework import status
from organizations.models import Organization, Domain

User = get_user_model()


class AuthenticationTestCase(TestCase):
    """Test authentication endpoints."""
    
    def setUp(self):
        """Set up test organization and user."""
        # Organizations must be created in public schema
        with schema_context('public'):
            self.org = Organization.objects.create(
                name='Test Bank',
                schema_name='test_bank'
            )
            Domain.objects.create(
                domain='testbank.localhost',
                tenant=self.org,
                is_primary=True
            )
        
        from django.core.management import call_command
        call_command('migrate_schemas', tenant='test_bank', verbosity=0)
        
        with tenant_context(self.org):
            self.user = User.objects.create_user(
                username='testuser',
                email='test@testbank.com',
                password='testpass123',
                role='CONSUMER'
            )
        
        self.client = APIClient()
        self.client.defaults['HTTP_X_DTS_SCHEMA'] = 'test_bank'
    
    def test_login_success(self):
        """Test successful login."""
        response = self.client.post(
            '/api/auth/users/login/',
            {
                'username': 'testuser',
                'password': 'testpass123',
                'schema': 'test_bank'
            },
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('tokens', response.data)
        self.assertIn('access', response.data['tokens'])
        self.assertIn('refresh', response.data['tokens'])
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'testuser')
    
    def test_login_failure(self):
        """Test login with invalid credentials."""
        response = self.client.post(
            '/api/auth/users/login/',
            {
                'username': 'testuser',
                'password': 'wrongpassword',
                'schema': 'test_bank'
            },
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_login_missing_schema(self):
        """Test login without schema header."""
        client = APIClient()  # No schema header
        response = client.post(
            '/api/auth/users/login/',
            {
                'username': 'testuser',
                'password': 'testpass123'
            },
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Tenant schema required', str(response.data))
    
    def test_get_current_user(self):
        """Test getting current user profile."""
        # First login to get token
        login_response = self.client.post(
            '/api/auth/users/login/',
            {
                'username': 'testuser',
                'password': 'testpass123',
                'schema': 'test_bank'
            },
            format='json'
        )
        
        token = login_response.data['tokens']['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.get('/api/auth/users/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'testuser')
        self.assertEqual(response.data['role'], 'CONSUMER')


class UserRegistrationTestCase(TestCase):
    """Test user registration."""
    
    def setUp(self):
        """Set up test organization."""
        # Organizations must be created in public schema
        with schema_context('public'):
            self.org = Organization.objects.create(
                name='Test Bank',
                schema_name='test_bank'
            )
            Domain.objects.create(
                domain='testbank.localhost',
                tenant=self.org,
                is_primary=True
            )
        
        from django.core.management import call_command
        call_command('migrate_schemas', tenant='test_bank', verbosity=0)
        
        self.client = APIClient()
        self.client.defaults['HTTP_X_DTS_SCHEMA'] = 'test_bank'
    
    def test_register_user(self):
        """Test user registration."""
        data = {
            'username': 'newuser',
            'email': 'newuser@testbank.com',
            'password': 'securepass123',
            'password_confirm': 'securepass123',  # Required by serializer
            'first_name': 'New',
            'last_name': 'User',
            'role': 'CONSUMER'
        }
        
        response = self.client.post(
            '/api/auth/users/register/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'newuser')
        
        # Verify user was created in tenant
        with tenant_context(self.org):
            self.assertTrue(User.objects.filter(username='newuser').exists())


class MultiTenantUserIsolationTestCase(TestCase):
    """Test user isolation across tenants."""
    
    def setUp(self):
        """Set up multiple organizations."""
        # Organizations must be created in public schema
        with schema_context('public'):
            self.org1 = Organization.objects.create(
                name='Test Bank',
                schema_name='test_bank'
            )
            Domain.objects.create(
                domain='testbank.localhost',
                tenant=self.org1,
                is_primary=True
            )
            
            self.org2 = Organization.objects.create(
                name='Second Bank',
                schema_name='second_bank'
            )
            Domain.objects.create(
                domain='secondbank.localhost',
                tenant=self.org2,
                is_primary=True
            )
        
        from django.core.management import call_command
        call_command('migrate_schemas', tenant='test_bank', verbosity=0)
        call_command('migrate_schemas', tenant='second_bank', verbosity=0)
        
        with tenant_context(self.org1):
            self.user1 = User.objects.create_user(
                username='user1',
                email='user1@testbank.com',
                password='testpass123',
                role='CONSUMER'
            )
        
        with tenant_context(self.org2):
            self.user2 = User.objects.create_user(
                username='user1',  # Same username, different tenant
                email='user1@secondbank.com',
                password='testpass123',
                role='CONSUMER'
            )
    
    def test_users_isolated_by_tenant(self):
        """Test that users with same username in different tenants are isolated."""
        with tenant_context(self.org1):
            user = User.objects.get(username='user1')
            self.assertEqual(user.email, 'user1@testbank.com')
            self.assertFalse(User.objects.filter(email='user1@secondbank.com').exists())
        
        with tenant_context(self.org2):
            user = User.objects.get(username='user1')
            self.assertEqual(user.email, 'user1@secondbank.com')
            self.assertFalse(User.objects.filter(email='user1@testbank.com').exists())
    
    def test_login_tenant_specific(self):
        """Test that login works correctly for each tenant."""
        client1 = APIClient()
        client1.defaults['HTTP_X_DTS_SCHEMA'] = 'test_bank'
        
        response1 = client1.post(
            '/api/auth/users/login/',
            {
                'username': 'user1',
                'password': 'testpass123',
                'schema': 'test_bank'
            },
            format='json'
        )
        
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        self.assertEqual(response1.data['user']['email'], 'user1@testbank.com')
        
        client2 = APIClient()
        client2.defaults['HTTP_X_DTS_SCHEMA'] = 'second_bank'
        
        response2 = client2.post(
            '/api/auth/users/login/',
            {
                'username': 'user1',
                'password': 'testpass123',
                'schema': 'second_bank'
            },
            format='json'
        )
        
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertEqual(response2.data['user']['email'], 'user1@secondbank.com')

