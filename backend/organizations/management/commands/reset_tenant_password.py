"""
Management command to reset a user's password in a tenant context.
Usage: python manage.py reset_tenant_password --schema testbank --username admin
"""
from django.core.management.base import BaseCommand
from django_tenants.utils import tenant_context
from organizations.models import Organization
from users.models import User
from django.contrib.auth.hashers import make_password
import getpass


class Command(BaseCommand):
    help = 'Reset a user password in a tenant context'

    def add_arguments(self, parser):
        parser.add_argument(
            '--schema',
            type=str,
            required=True,
            help='Tenant schema name (e.g., testbank)',
        )
        parser.add_argument(
            '--username',
            type=str,
            required=True,
            help='Username to reset password for',
        )

    def handle(self, *args, **options):
        schema_name = options['schema']
        username = options['username']

        try:
            organization = Organization.objects.get(schema_name=schema_name)
        except Organization.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"Organization with schema '{schema_name}' not found."))
            return

        with tenant_context(organization):
            try:
                user = User.objects.get(username=username)
                
                # Prompt for new password
                self.stdout.write(f"Resetting password for user: {username}")
                password = getpass.getpass("Enter new password: ")
                password_confirm = getpass.getpass("Enter new password again: ")
                
                if password != password_confirm:
                    self.stderr.write(self.style.ERROR("Passwords don't match!"))
                    return
                
                if not password:
                    self.stderr.write(self.style.ERROR("Password cannot be empty!"))
                    return
                
                user.set_password(password)
                user.save()
                
                self.stdout.write(self.style.SUCCESS(f"Password reset successfully for user: {username}"))
                
            except User.DoesNotExist:
                self.stderr.write(self.style.ERROR(f"User '{username}' not found in tenant '{schema_name}'."))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Error resetting password: {e}"))

