"""
Management command to list all tenants/organizations.
Usage: python manage.py list_tenants
"""
from django.core.management.base import BaseCommand
from organizations.models import Organization


class Command(BaseCommand):
    help = 'List all organizations (tenants)'

    def handle(self, *args, **options):
        organizations = Organization.objects.all()
        
        if not organizations.exists():
            self.stdout.write(self.style.WARNING("No organizations found."))
            return
        
        self.stdout.write(self.style.SUCCESS(f"Found {organizations.count()} organization(s):\n"))
        
        for org in organizations:
            self.stdout.write(f"  - Name: {org.name}")
            self.stdout.write(f"    Schema: {org.schema_name}")
            domains = org.domains.all()
            if domains.exists():
                self.stdout.write(f"    Domains: {', '.join([d.domain for d in domains])}")
            self.stdout.write("")


