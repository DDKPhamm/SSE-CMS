"""
Organization views for managing tenants.

Note: Organization management is typically restricted to system administrators.
For PoC, we'll provide basic CRUD operations.
"""
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from .models import Organization
from .serializers import OrganizationSerializer


class OrganizationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing organizations.
    
    In production, this would be restricted to system administrators only.
    """
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated]  # TODO: Add admin-only permission
    
    def get_queryset(self):
        """Return all organizations (admin only in production)."""
        return Organization.objects.all()

