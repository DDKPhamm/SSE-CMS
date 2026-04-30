"""
API tests for the problems app using Django REST Framework test client.
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django_tenants.utils import tenant_context
from rest_framework.test import APIClient
from rest_framework import status
from organizations.models import Organization, Domain
from .models import Problem

User = get_user_model()


class ProblemAPITestCase(TestCase):
    """Test Problem API endpoints."""
    
    def setUp(self):
        """Set up test organization, users, and API client."""
        # Organizations must be created in public schema
        from django_tenants.utils import schema_context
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
            self.consumer = User.objects.create_user(
                username='consumer1',
                email='consumer1@testbank.com',
                password='testpass123',
                role='CONSUMER'
            )
            self.agent = User.objects.create_user(
                username='agent1',
                email='agent1@testbank.com',
                password='testpass123',
                role='HELP_DESK_AGENT'
            )
            self.support = User.objects.create_user(
                username='support1',
                email='support1@testbank.com',
                password='testpass123',
                role='SUPPORT_PERSON'
            )
        
        self.client = APIClient()
        # Set tenant header for all requests
        self.client.defaults['HTTP_X_DTS_SCHEMA'] = 'test_bank'
    
    def get_auth_token(self, username, password):
        """Helper to get JWT token for a user."""
        response = self.client.post(
            '/api/auth/users/login/',
            {
                'username': username,
                'password': password,
                'schema': 'test_bank'
            },
            format='json'
        )
        if response.status_code == status.HTTP_200_OK:
            return response.data['tokens']['access']
        return None
    
    def test_list_problems_as_consumer(self):
        """Test that consumers can list their own problems."""
        token = self.get_auth_token('consumer1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        with tenant_context(self.org):
            Problem.objects.create(
                title='Consumer Problem',
                description='Test problem',
                consumer=self.consumer
            )
        
        response = self.client.get('/api/problems/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data.get('results', response.data)), 1)
    
    def test_create_problem_as_consumer(self):
        """Test that consumers can create problems."""
        token = self.get_auth_token('consumer1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {
            'title': 'New Problem',
            'description': 'This is a new problem',
            'category': 'TECHNICAL',
            'priority': 'HIGH'
        }
        
        response = self.client.post('/api/problems/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'New Problem')
        self.assertIsNotNone(response.data['problem_id'])
    
    def test_list_all_problems_as_agent(self):
        """Test that agents can see all problems."""
        token = self.get_auth_token('agent1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        with tenant_context(self.org):
            Problem.objects.create(
                title='Problem 1',
                description='Test',
                consumer=self.consumer
            )
            Problem.objects.create(
                title='Problem 2',
                description='Test',
                consumer=self.consumer
            )
        
        response = self.client.get('/api/problems/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Agents should see all problems
        results = response.data.get('results', response.data)
        self.assertGreaterEqual(len(results), 2)
    
    def test_assign_problem(self):
        """Test assigning a problem to a support person."""
        token = self.get_auth_token('agent1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='Test',
                consumer=self.consumer
            )
        
        data = {'assigned_to_id': self.support.id}
        response = self.client.post(
            f'/api/problems/{problem.id}/assign/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Problem assigned successfully')
        
        # Verify problem was updated
        with tenant_context(self.org):
            updated_problem = Problem.objects.get(id=problem.id)
            self.assertEqual(updated_problem.assigned_to, self.support)
            self.assertEqual(updated_problem.status, 'ASSIGNED')
    
    def test_update_problem_status(self):
        """Test updating problem status."""
        token = self.get_auth_token('support1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='Test',
                consumer=self.consumer,
                assigned_to=self.support,
                status='ASSIGNED'
            )
        
        data = {
            'status': 'IN_PROGRESS',
            'resolution_notes': 'Working on it'
        }
        
        response = self.client.patch(
            f'/api/problems/{problem.id}/update_status/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'IN_PROGRESS')
        
        # Verify problem was updated
        with tenant_context(self.org):
            updated_problem = Problem.objects.get(id=problem.id)
            self.assertEqual(updated_problem.status, 'IN_PROGRESS')
    
    def test_unauthorized_access(self):
        """Test that unauthenticated requests are rejected."""
        response = self.client.get('/api/problems/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_problem_history_endpoint(self):
        """Test retrieving problem history."""
        token = self.get_auth_token('consumer1', 'testpass123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='Test',
                consumer=self.consumer
            )
            from .models import ProblemHistory
            ProblemHistory.objects.create(
                problem=problem,
                changed_by=self.consumer,
                action='CREATED',
                notes='Initial creation'
            )
        
        response = self.client.get(f'/api/problems/{problem.id}/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

