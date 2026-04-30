"""
Problem views (hardened).

# SECURITY FIX (file-level)
# Weakness IDs: W3, W4
# Fix IDs:      F3 (input sanitisation at serializer), F4 (RBAC at view)
"""

import logging

from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Assignment, Problem, ProblemHistory
from .permissions import (
    IsAgentForAssignment,
    IsOwnerOrStaff,
    IsStaffForStatusChange,
)
from .serializers import (
    AssignmentSerializer,
    ProblemHistorySerializer,
    ProblemListSerializer,
    ProblemSerializer,
    sanitize_user_html,
)


logger = logging.getLogger('cms.security')


class ProblemViewSet(viewsets.ModelViewSet):
    """ViewSet for managing problems.

    Tenant isolation is enforced by SecureTenantMiddleware + django-tenants.
    Role-based authorization is enforced here via custom permission classes.
    """

    queryset = Problem.objects.all()

    def get_permissions(self):
        """Map HTTP actions to the strongest applicable permission class."""
        # SECURITY FIX
        # Weakness ID: W4
        # Fix ID:      F4 - Role-based authorization on all endpoints
        # STRIDE:      Elevation of Privilege
        # OWASP:       A01 Broken Access Control
        # CWE:         CWE-862, CWE-863
        # CIA:         Confidentiality, Integrity
        # ASVS:        V8.2 General Authorization Design
        # D3FEND:      D3-UAP User Authorization Policy
        if self.action == 'assign':
            return [permissions.IsAuthenticated(), IsAgentForAssignment(), IsOwnerOrStaff()]
        if self.action in ('update_status', 'update', 'partial_update', 'destroy'):
            return [permissions.IsAuthenticated(), IsStaffForStatusChange(), IsOwnerOrStaff()]
        if self.action in ('retrieve', 'history'):
            return [permissions.IsAuthenticated(), IsOwnerOrStaff()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == 'list':
            return ProblemListSerializer
        return ProblemSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_consumer:
            return Problem.objects.filter(consumer=user)
        if user.is_help_desk_agent or user.is_manager or user.is_admin:
            return Problem.objects.all()
        if user.is_support_person:
            return Problem.objects.filter(
                Q(assigned_to=user) | Q(assigned_to__isnull=True)
            )
        return Problem.objects.none()

    def perform_create(self, serializer):
        if self.request.user.is_consumer:
            serializer.save(consumer=self.request.user)
        else:
            serializer.save()

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """Assign a problem to a support person (staff-only)."""
        problem = self.get_object()
        assigned_to_id = request.data.get('assigned_to_id')
        if not assigned_to_id:
            return Response(
                {'error': 'assigned_to_id is required'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            assigned_to_id = int(assigned_to_id)
        except (TypeError, ValueError):
            return Response(
                {'error': 'assigned_to_id must be an integer.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from users.models import User
        try:
            assigned_to = User.objects.get(id=assigned_to_id)
            if assigned_to.role not in ['SUPPORT_PERSON', 'HELP_DESK_AGENT']:
                return Response(
                    {'error': 'User must be a support person or help desk agent'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        problem.assigned_to = assigned_to
        problem.status = 'ASSIGNED'
        problem.save()

        safe_notes = sanitize_user_html(request.data.get('notes', ''), max_length=1000)
        assignment = Assignment.objects.create(
            problem=problem,
            assigned_to=assigned_to,
            assigned_by=request.user,
            notes=safe_notes,
        )
        ProblemHistory.objects.create(
            problem=problem,
            changed_by=request.user,
            action='ASSIGNED',
            notes=f'Assigned to {assigned_to.username}',
        )
        logger.info(
            'Problem %s assigned to %s by %s',
            problem.problem_id, assigned_to.username, request.user.username,
        )
        return Response({
            'message': 'Problem assigned successfully',
            'assignment': AssignmentSerializer(assignment).data,
        })

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update problem status (staff-only)."""
        problem = self.get_object()
        new_status = request.data.get('status')
        raw_notes = request.data.get('resolution_notes', '')
        resolution_notes = sanitize_user_html(raw_notes, max_length=5000)

        if new_status not in dict(Problem.STATUS_CHOICES):
            return Response(
                {'error': 'Invalid status'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = problem.status
        problem.status = new_status

        if new_status == 'RESOLVED':
            problem.resolution_notes = resolution_notes
            problem.resolved_by = request.user
            from django.utils import timezone
            problem.resolved_at = timezone.now()
        elif new_status == 'IN_PROGRESS':
            problem.assigned_to = request.user

        problem.save()

        ProblemHistory.objects.create(
            problem=problem,
            changed_by=request.user,
            action='STATUS_CHANGED',
            old_value=old_status,
            new_value=new_status,
            notes=resolution_notes,
        )
        logger.info(
            'Problem %s status %s -> %s by %s',
            problem.problem_id, old_status, new_status, request.user.username,
        )
        return Response(ProblemSerializer(problem).data)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        problem = self.get_object()
        history = problem.history.all()
        return Response(ProblemHistorySerializer(history, many=True).data)
