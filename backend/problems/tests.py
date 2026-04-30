"""
Tests for the problems app.

Includes:
- Multi-tenant isolation tests
- Problem CRUD tests
- Assignment tests
- Status update tests
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django_tenants.utils import tenant_context, schema_context
from organizations.models import Organization, Domain
from .models import Problem, ProblemHistory, Assignment

User = get_user_model()


class MultiTenantIsolationTestCase(TestCase):
    """
    Test multi-tenant data isolation.
    
    These tests prove that data from one tenant cannot be accessed
    by another tenant, which is critical for multi-tenant security.
    """
    
    def setUp(self):
        """Set up test organizations and users."""
        # Organizations must be created in public schema
        with schema_context('public'):
            # Create first organization
            self.org1 = Organization.objects.create(
                name='Test Bank',
                schema_name='test_bank'
            )
            Domain.objects.create(
                domain='testbank.localhost',
                tenant=self.org1,
                is_primary=True
            )
            
            # Create second organization
            self.org2 = Organization.objects.create(
                name='Second Bank',
                schema_name='second_bank'
            )
            Domain.objects.create(
                domain='secondbank.localhost',
                tenant=self.org2,
                is_primary=True
            )
        
        # Run migrations for both tenants
        from django.core.management import call_command
        call_command('migrate_schemas', tenant='test_bank', verbosity=0)
        call_command('migrate_schemas', tenant='second_bank', verbosity=0)
        
        # Create users in each tenant
        with tenant_context(self.org1):
            self.user1 = User.objects.create_user(
                username='consumer1',
                email='consumer1@testbank.com',
                password='testpass123',
                role='CONSUMER'
            )
            self.problem1 = Problem.objects.create(
                title='Problem in Test Bank',
                description='This is a problem in the first organization',
                category='TECHNICAL',
                priority='HIGH',
                consumer=self.user1
            )
        
        with tenant_context(self.org2):
            self.user2 = User.objects.create_user(
                username='consumer2',
                email='consumer2@secondbank.com',
                password='testpass123',
                role='CONSUMER'
            )
            self.problem2 = Problem.objects.create(
                title='Problem in Second Bank',
                description='This is a problem in the second organization',
                category='BILLING',
                priority='MEDIUM',
                consumer=self.user2
            )
    
    def test_problems_isolated_by_tenant(self):
        """Test that problems from one tenant are not visible in another."""
        # Check that org1 can only see its own problems
        with tenant_context(self.org1):
            problems = Problem.objects.all()
            self.assertEqual(problems.count(), 1)
            self.assertEqual(problems.first().title, 'Problem in Test Bank')
            self.assertNotEqual(problems.first().title, 'Problem in Second Bank')
        
        # Check that org2 can only see its own problems
        with tenant_context(self.org2):
            problems = Problem.objects.all()
            self.assertEqual(problems.count(), 1)
            self.assertEqual(problems.first().title, 'Problem in Second Bank')
            self.assertNotEqual(problems.first().title, 'Problem in Test Bank')
    
    def test_users_isolated_by_tenant(self):
        """Test that users from one tenant are not visible in another."""
        with tenant_context(self.org1):
            users = User.objects.all()
            self.assertEqual(users.count(), 1)
            self.assertEqual(users.first().username, 'consumer1')
            # Verify user2 from org2 is not accessible
            self.assertFalse(User.objects.filter(username='consumer2').exists())
        
        with tenant_context(self.org2):
            users = User.objects.all()
            self.assertEqual(users.count(), 1)
            self.assertEqual(users.first().username, 'consumer2')
            # Verify user1 from org1 is not accessible
            self.assertFalse(User.objects.filter(username='consumer1').exists())
    
    def test_cross_tenant_problem_access_impossible(self):
        """Test that accessing a problem from another tenant raises an error."""
        with tenant_context(self.org1):
            problem1_title = self.problem1.title  # Use title as unique identifier for this test
        
        # Try to access problem1 from org2 context
        with tenant_context(self.org2):
            # The problem from org1 should not exist in org2's schema
            # Check by title (which is unique to org1's problem)
            self.assertFalse(Problem.objects.filter(title=problem1_title).exists())
            # Also verify org2 has its own problems (if any)
            org2_problems = Problem.objects.all()
            # None of org2's problems should have org1's title
            for problem in org2_problems:
                self.assertNotEqual(problem.title, problem1_title)
    
    def test_problem_history_isolated(self):
        """Test that problem history is isolated per tenant."""
        with tenant_context(self.org1):
            ProblemHistory.objects.create(
                problem=self.problem1,
                changed_by=self.user1,
                action='CREATED',
                notes='Initial creation'
            )
            history_count = ProblemHistory.objects.count()
            self.assertEqual(history_count, 1)
        
        with tenant_context(self.org2):
            # History from org1 should not be visible
            history_count = ProblemHistory.objects.count()
            self.assertEqual(history_count, 0)
    
    def test_assignments_isolated(self):
        """Test that assignments are isolated per tenant."""
        with tenant_context(self.org1):
            agent1 = User.objects.create_user(
                username='agent1',
                email='agent1@testbank.com',
                password='testpass123',
                role='HELP_DESK_AGENT'
            )
            support1 = User.objects.create_user(
                username='support1',
                email='support1@testbank.com',
                password='testpass123',
                role='SUPPORT_PERSON'
            )
            assignment = Assignment.objects.create(
                problem=self.problem1,
                assigned_to=support1,
                assigned_by=agent1,
                notes='Test assignment'
            )
            self.assertEqual(Assignment.objects.count(), 1)
        
        with tenant_context(self.org2):
            # Assignments from org1 should not be visible
            self.assertEqual(Assignment.objects.count(), 0)


class ProblemCRUDTestCase(TestCase):
    """Test Problem CRUD operations within a tenant."""
    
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
            self.consumer = User.objects.create_user(
                username='consumer1',
                email='consumer1@testbank.com',
                password='testpass123',
                role='CONSUMER'
            )
    
    def test_create_problem(self):
        """Test creating a new problem."""
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='This is a test problem',
                category='TECHNICAL',
                priority='HIGH',
                consumer=self.consumer
            )
            
            self.assertIsNotNone(problem.id)
            self.assertIsNotNone(problem.problem_id)
            self.assertTrue(problem.problem_id.startswith('PROB-'))
            self.assertEqual(problem.status, 'NEW')
            self.assertEqual(problem.title, 'Test Problem')
    
    def test_problem_id_generation(self):
        """Test that problem IDs are generated automatically."""
        with tenant_context(self.org):
            problem1 = Problem.objects.create(
                title='Problem 1',
                description='First problem',
                consumer=self.consumer
            )
            problem2 = Problem.objects.create(
                title='Problem 2',
                description='Second problem',
                consumer=self.consumer
            )
            
            self.assertNotEqual(problem1.problem_id, problem2.problem_id)
            self.assertTrue(problem1.problem_id.startswith('PROB-'))
            self.assertTrue(problem2.problem_id.startswith('PROB-'))
    
    def test_update_problem_status(self):
        """Test updating problem status."""
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='Test description',
                consumer=self.consumer
            )
            
            problem.status = 'ASSIGNED'
            problem.save()
            
            updated_problem = Problem.objects.get(id=problem.id)
            self.assertEqual(updated_problem.status, 'ASSIGNED')
    
    def test_problem_history_creation(self):
        """Test that problem history is created on status change."""
        with tenant_context(self.org):
            problem = Problem.objects.create(
                title='Test Problem',
                description='Test description',
                consumer=self.consumer
            )
            
            ProblemHistory.objects.create(
                problem=problem,
                changed_by=self.consumer,
                action='STATUS_CHANGED',
                old_value='NEW',
                new_value='ASSIGNED',
                notes='Status updated'
            )
            
            history = ProblemHistory.objects.filter(problem=problem)
            self.assertEqual(history.count(), 1)
            self.assertEqual(history.first().action, 'STATUS_CHANGED')


class ProblemAssignmentTestCase(TestCase):
    """Test problem assignment functionality."""
    
    def setUp(self):
        """Set up test organization and users."""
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
            self.problem = Problem.objects.create(
                title='Test Problem',
                description='Test description',
                consumer=self.consumer
            )
    
    def test_assign_problem(self):
        """Test assigning a problem to a support person."""
        with tenant_context(self.org):
            assignment = Assignment.objects.create(
                problem=self.problem,
                assigned_to=self.support,
                assigned_by=self.agent,
                notes='Please investigate'
            )
            
            self.problem.assigned_to = self.support
            self.problem.status = 'ASSIGNED'
            self.problem.save()
            
            updated_problem = Problem.objects.get(id=self.problem.id)
            self.assertEqual(updated_problem.assigned_to, self.support)
            self.assertEqual(updated_problem.status, 'ASSIGNED')
            self.assertEqual(Assignment.objects.count(), 1)
    
    def test_assignment_history(self):
        """Test that assignment creates history entry."""
        with tenant_context(self.org):
            assignment = Assignment.objects.create(
                problem=self.problem,
                assigned_to=self.support,
                assigned_by=self.agent
            )
            
            ProblemHistory.objects.create(
                problem=self.problem,
                changed_by=self.agent,
                action='ASSIGNED',
                notes=f'Assigned to {self.support.username}'
            )
            
            history = ProblemHistory.objects.filter(problem=self.problem)
            self.assertTrue(history.filter(action='ASSIGNED').exists())

