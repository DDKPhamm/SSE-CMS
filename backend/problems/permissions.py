"""
Custom permission classes for the problems app.

# SECURITY FIX
# Weakness ID: W4
# Fix ID:      F4 - Role-based authorization on all staff-only endpoints
# STRIDE:      Elevation of Privilege
# OWASP:       A01 Broken Access Control
# CWE:         CWE-862 Missing Authorization; CWE-863 Incorrect Authorization
# CIA:         Confidentiality, Integrity
# ASVS:        V8.2 General Authorization Design; V13 API Security
# D3FEND:      D3-UAP User Authorization Policy; D3-UBA User Behavior Analysis
"""

from rest_framework import permissions


STAFF_ROLES = {'HELP_DESK_AGENT', 'SUPPORT_PERSON', 'MANAGER', 'ADMIN'}
AGENT_ROLES = {'HELP_DESK_AGENT', 'MANAGER', 'ADMIN'}


class IsAgentForAssignment(permissions.BasePermission):
    """Only help-desk agents, managers or admins may (re)assign problems."""

    message = 'Only help-desk agents, managers or admins can assign problems.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and
                    getattr(request.user, 'role', None) in AGENT_ROLES)


class IsStaffForStatusChange(permissions.BasePermission):
    """Only staff (agents, support, managers, admins) may change problem status
    or write resolution notes. Consumers are read-only on these fields.
    """

    message = 'Only staff users can change problem status or add resolution notes.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and
                    getattr(request.user, 'role', None) in STAFF_ROLES)


class IsOwnerOrStaff(permissions.BasePermission):
    """Object-level permission: consumers can touch their own problems only;
    staff can touch any problem in their tenant.

    Combined with the tenant-scoped query in ProblemViewSet.get_queryset, this
    gives defence in depth: even if the queryset filter is accidentally
    loosened, the object-level check still blocks cross-user reads/writes.
    """

    message = 'You do not have permission to access this problem.'

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        role = getattr(user, 'role', None)
        if role in STAFF_ROLES:
            return True
        return getattr(obj, 'consumer_id', None) == user.id
