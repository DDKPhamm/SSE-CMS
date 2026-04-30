"""
Management command to create an organization (tenant) and a superuser.
Usage: python manage.py setup_tenant --org-name "Test Bank" --domain "testbank.localhost" --username admin --email admin@testbank.com
"""
from django.core.management.base import BaseCommand
from django_tenants.utils import tenant_context
from organizations.models import Organization, Domain
from users.models import User


class Command(BaseCommand):
    help = 'Create an organization (tenant) and optionally a superuser'

    def add_arguments(self, parser):
        parser.add_argument(
            '--org-name',
            type=str,
            required=True,
            help='Organization name',
        )
        parser.add_argument(
            '--domain',
            type=str,
            required=True,
            help='Domain for the organization (e.g., testbank.localhost)',
        )
        parser.add_argument(
            '--username',
            type=str,
            help='Username for superuser (optional)',
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Email for superuser (optional)',
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password for superuser (optional, will prompt if not provided)',
        )

    def handle(self, *args, **options):
        org_name = options['org_name']
        domain = options['domain']
        username = options.get('username')
        email = options.get('email')
        password = options.get('password')

        # Create organization
        self.stdout.write(f'Creating organization: {org_name}...')
        # Generate schema_name from org_name (lowercase, no spaces)
        schema_name = org_name.lower().replace(' ', '_').replace('-', '_')
        
        organization, created = Organization.objects.get_or_create(
            name=org_name,
            defaults={'schema_name': schema_name}
        )

        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Organization "{org_name}" created'))
        else:
            self.stdout.write(self.style.WARNING(f'Organization "{org_name}" already exists'))

        # Create domain
        domain_obj, domain_created = Domain.objects.get_or_create(
            domain=domain,
            defaults={'tenant': organization, 'is_primary': True}
        )

        if domain_created:
            self.stdout.write(self.style.SUCCESS(f'✓ Domain "{domain}" created'))
        else:
            self.stdout.write(self.style.WARNING(f'Domain "{domain}" already exists'))

        # Run migrations for this tenant
        self.stdout.write('Running migrations for tenant schema...')
        from django.core.management import call_command
        call_command('migrate_schemas', schema_name=organization.schema_name)

        # Create superuser if requested
        if username:
            self.stdout.write(f'Creating superuser: {username}...')
            with tenant_context(organization):
                if User.objects.filter(username=username).exists():
                    self.stdout.write(self.style.WARNING(f'User "{username}" already exists'))
                else:
                    if not password:
                        from getpass import getpass
                        password = getpass('Password: ')
                        password_confirm = getpass('Password (again): ')
                        if password != password_confirm:
                            self.stdout.write(self.style.ERROR('Passwords do not match'))
                            return

                    user = User.objects.create_user(
                        username=username,
                        email=email or f'{username}@{domain}',
                        password=password,
                        is_staff=True,
                        is_superuser=True,
                        role='SYSTEM_ADMINISTRATOR'
                    )
                    self.stdout.write(self.style.SUCCESS(f'✓ Superuser "{username}" created'))
                    self.stdout.write(f'  Email: {user.email}')
                    self.stdout.write(f'  Role: {user.role}')

        self.stdout.write(self.style.SUCCESS('\n✓ Setup complete!'))
        self.stdout.write(f'\nTo access this organization, use domain: {domain}')

