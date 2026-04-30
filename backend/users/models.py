"""
User models for the CMS system.

This app defines the User model with role-based access control.
For PoC, we'll use a simplified user model with role field.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser.
    
    Roles:
    - CONSUMER: End users who register problems
    - HELP_DESK_AGENT: Agents who receive calls and assign problems
    - SUPPORT_PERSON: Staff who resolve problems
    - MANAGER: Managers who monitor performance
    - ADMIN: System administrators
    """
    ROLE_CHOICES = [
        ('CONSUMER', 'Consumer'),
        ('HELP_DESK_AGENT', 'Help Desk Agent'),
        ('SUPPORT_PERSON', 'Support Person'),
        ('MANAGER', 'Manager'),
        ('ADMIN', 'Administrator'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='CONSUMER')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Multi-tenant: Users belong to an organization (stored in public schema)
    # The organization is determined by the current tenant schema
    # We'll use django-tenants to ensure users can only access their org's data
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
        ]
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_consumer(self):
        return self.role == 'CONSUMER'
    
    @property
    def is_help_desk_agent(self):
        return self.role == 'HELP_DESK_AGENT'
    
    @property
    def is_support_person(self):
        return self.role == 'SUPPORT_PERSON'
    
    @property
    def is_manager(self):
        return self.role == 'MANAGER'
    
    @property
    def is_admin(self):
        return self.role == 'ADMIN'

