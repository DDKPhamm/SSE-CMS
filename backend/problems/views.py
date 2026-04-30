"""
Problem views for managing problems.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from .models import Problem, ProblemHistory, Assignment
from .serializers import ProblemSerializer, ProblemListSerializer, AssignmentSerializer


class ProblemViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing problems.
    
    Multi-tenant isolation is automatically handled by django-tenants middleware.
    Users can only see problems from their organization's schema.
    """
    queryset = Problem.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ProblemListSerializer
        return ProblemSerializer
    
    def get_queryset(self):
        """Filter problems based on user role."""
        user = self.request.user
        
        if user.is_consumer:
            # Consumers see only their own problems
            return Problem.objects.filter(consumer=user)
        elif user.is_help_desk_agent or user.is_manager or user.is_admin:
            # Agents, managers, and admins see all problems in their organization
            return Problem.objects.all()
        elif user.is_support_person:
            # Support persons see assigned problems and unassigned problems
            return Problem.objects.filter(
                Q(assigned_to=user) | Q(assigned_to__isnull=True)
            )
        else:
            return Problem.objects.none()
    
    def perform_create(self, serializer):
        """Create problem and set consumer."""
        # Set consumer to current user if they're a consumer
        if self.request.user.is_consumer:
            serializer.save(consumer=self.request.user)
        else:
            # For agents creating problems on behalf of consumers
            serializer.save()
    
    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """Assign a problem to a support person."""
        problem = self.get_object()
        assigned_to_id = request.data.get('assigned_to_id')
        
        if not assigned_to_id:
            return Response(
                {'error': 'assigned_to_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from users.models import User
        try:
            assigned_to = User.objects.get(id=assigned_to_id)
            if assigned_to.role not in ['SUPPORT_PERSON', 'HELP_DESK_AGENT']:
                return Response(
                    {'error': 'User must be a support person or help desk agent'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Update problem assignment
        problem.assigned_to = assigned_to
        problem.status = 'ASSIGNED'
        problem.save()
        
        # Create assignment record
        assignment = Assignment.objects.create(
            problem=problem,
            assigned_to=assigned_to,
            assigned_by=request.user,
            notes=request.data.get('notes', '')
        )
        
        # Create history entry
        ProblemHistory.objects.create(
            problem=problem,
            changed_by=request.user,
            action='ASSIGNED',
            notes=f'Assigned to {assigned_to.username}'
        )
        
        return Response({
            'message': 'Problem assigned successfully',
            'assignment': AssignmentSerializer(assignment).data
        })
    
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update problem status."""
        problem = self.get_object()
        new_status = request.data.get('status')
        resolution_notes = request.data.get('resolution_notes', '')
        
        if new_status not in dict(Problem.STATUS_CHOICES):
            return Response(
                {'error': 'Invalid status'},
                status=status.HTTP_400_BAD_REQUEST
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
        
        # Create history entry
        ProblemHistory.objects.create(
            problem=problem,
            changed_by=request.user,
            action='STATUS_CHANGED',
            old_value=old_status,
            new_value=new_status,
            notes=resolution_notes
        )
        
        return Response(ProblemSerializer(problem).data)
    
    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """Get problem history."""
        problem = self.get_object()
        history = problem.history.all()
        from .serializers import ProblemHistorySerializer
        return Response(ProblemHistorySerializer(history, many=True).data)

