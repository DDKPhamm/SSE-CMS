"""
Organization models for multi-tenant architecture.

This app defines the tenant model (Organization) and domain model (Domain)
required by django-tenants for schema-based multi-tenancy.
"""
from django.db import models
from django_tenants.models import TenantMixin, DomainMixin


class Organization(TenantMixin):
    """
    Organization (Tenant) model.
    
    Each organization represents a company using the CMS system.
    Each organization gets its own database schema for complete data isolation.
    """
    name = models.CharField(max_length=100, unique=True)
    schema_name = models.CharField(max_length=63, unique=True)
    
    # Organization metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Tenant settings
    auto_create_schema = True
    auto_drop_schema = False
    
    class Meta:
        db_table = 'organizations'
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
    
    def __str__(self):
        return self.name


class Domain(DomainMixin):
    """
    Domain model for routing requests to the correct tenant.
    
    In production, this would map to actual domains (e.g., natwest.cms.com).
    For PoC, we'll use subdomain routing or header-based routing.
    """
    pass
    
    class Meta:
        db_table = 'domains'
        verbose_name = 'Domain'
        verbose_name_plural = 'Domains'

