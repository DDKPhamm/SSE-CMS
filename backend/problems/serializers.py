"""
Serializers for problems app.
"""
from rest_framework import serializers
from .models import Problem, ProblemHistory, Assignment
from users.serializers import UserSerializer


class ProblemHistorySerializer(serializers.ModelSerializer):
    """Serializer for ProblemHistory model."""
    changed_by = UserSerializer(read_only=True)
    
    class Meta:
        model = ProblemHistory
        fields = ['id', 'problem', 'changed_by', 'action', 'old_value', 'new_value', 
                  'notes', 'created_at']
        read_only_fields = ['id', 'created_at']


class AssignmentSerializer(serializers.ModelSerializer):
    """Serializer for Assignment model."""
    assigned_to = UserSerializer(read_only=True)
    assigned_by = UserSerializer(read_only=True)
    assigned_to_id = serializers.IntegerField(write_only=True, required=False)
    assigned_by_id = serializers.IntegerField(write_only=True, required=False)
    
    class Meta:
        model = Assignment
        fields = ['id', 'problem', 'assigned_to', 'assigned_by', 'assigned_to_id', 
                  'assigned_by_id', 'status', 'notes', 'created_at', 'completed_at']
        read_only_fields = ['id', 'created_at', 'completed_at']


class ProblemSerializer(serializers.ModelSerializer):
    """Serializer for Problem model."""
    consumer = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)
    resolved_by = UserSerializer(read_only=True)
    history = ProblemHistorySerializer(many=True, read_only=True)
    assignments = AssignmentSerializer(many=True, read_only=True)
    
    # Write-only fields for creation/updates
    consumer_id = serializers.IntegerField(write_only=True, required=False)
    assigned_to_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    
    class Meta:
        model = Problem
        fields = ['id', 'problem_id', 'title', 'description', 'category', 'priority', 
                  'status', 'consumer', 'consumer_id', 'assigned_to', 'assigned_to_id',
                  'resolution_notes', 'resolved_at', 'resolved_by', 'created_at', 
                  'updated_at', 'history', 'assignments']
        read_only_fields = ['id', 'problem_id', 'created_at', 'updated_at', 'resolved_at']
    
    def create(self, validated_data):
        """Create a new problem and log history."""
        consumer_id = validated_data.pop('consumer_id', None)
        if consumer_id:
            from users.models import User
            validated_data['consumer'] = User.objects.get(id=consumer_id)
        
        problem = Problem.objects.create(**validated_data)
        
        # Create history entry
        ProblemHistory.objects.create(
            problem=problem,
            changed_by=self.context['request'].user,
            action='CREATED',
            notes=f'Problem created: {problem.title}'
        )
        
        return problem
    
    def update(self, instance, validated_data):
        """Update problem and log changes."""
        # Track status changes
        old_status = instance.status
        new_status = validated_data.get('status', old_status)
        
        # Update fields
        for attr, value in validated_data.items():
            if attr == 'assigned_to_id':
                if value:
                    from users.models import User
                    instance.assigned_to = User.objects.get(id=value)
                else:
                    instance.assigned_to = None
            elif attr != 'consumer_id':  # Don't allow changing consumer
                setattr(instance, attr, value)
        
        instance.save()
        
        # Log status change
        if old_status != new_status:
            ProblemHistory.objects.create(
                problem=instance,
                changed_by=self.context['request'].user,
                action='STATUS_CHANGED',
                old_value=old_status,
                new_value=new_status
            )
        
        # Log assignment change
        if 'assigned_to_id' in validated_data:
            ProblemHistory.objects.create(
                problem=instance,
                changed_by=self.context['request'].user,
                action='ASSIGNED' if validated_data['assigned_to_id'] else 'UNASSIGNED',
                notes=f'Assigned to: {instance.assigned_to.username if instance.assigned_to else "Unassigned"}'
            )
        
        return instance


class ProblemListSerializer(serializers.ModelSerializer):
    """Simplified serializer for problem lists."""
    consumer_name = serializers.CharField(source='consumer.get_full_name', read_only=True)
    assigned_to_name = serializers.CharField(source='assigned_to.get_full_name', read_only=True)
    
    class Meta:
        model = Problem
        fields = ['id', 'problem_id', 'title', 'category', 'priority', 'status', 
                  'consumer_name', 'assigned_to_name', 'created_at', 'updated_at']

