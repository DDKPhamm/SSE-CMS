"""
Serializers for problems app (hardened).

# SECURITY FIX (file-level)
# Weakness ID: W3
# Fix ID:      F3 - Server-side HTML sanitisation of all free-text fields
# STRIDE:      Tampering, Information Disclosure
# OWASP:       A03 Injection (Cross-Site Scripting)
# CWE:         CWE-79 XSS, CWE-20 Improper Input Validation
# CIA:         Integrity, Confidentiality
# ASVS:        V1.2 Injection Prevention; V2 Validation and Business Logic
# D3FEND:      D3-DLV Domain Logic Validation; D3-IOV Input Output Validation
"""

import bleach
from rest_framework import serializers

from .models import Assignment, Problem, ProblemHistory
from users.serializers import UserSerializer


_ALLOWED_TAGS: list = []
_ALLOWED_ATTRIBUTES: dict = {}


def sanitize_user_html(value, max_length=5000):
    """Strip every HTML tag and enforce a length cap.

    Returns the sanitised string or raises serializers.ValidationError when
    the cleaned content exceeds the allowed length. NUL bytes and other
    control characters (except tab, newline, carriage-return) are removed.
    """
    if value is None:
        return value
    if not isinstance(value, str):
        raise serializers.ValidationError('Field must be a string.')

    cleaned = bleach.clean(
        value,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRIBUTES,
        strip=True,
    )
    cleaned = ''.join(
        ch for ch in cleaned
        if ch in ('\t', '\n', '\r') or ord(ch) >= 32
    )
    if len(cleaned) > max_length:
        raise serializers.ValidationError(
            f'Field exceeds maximum length of {max_length} characters.'
        )
    return cleaned.strip()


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

    def validate_notes(self, value):
        return sanitize_user_html(value, max_length=1000)


class ProblemSerializer(serializers.ModelSerializer):
    """Serializer for Problem model."""

    consumer = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)
    resolved_by = UserSerializer(read_only=True)
    history = ProblemHistorySerializer(many=True, read_only=True)
    assignments = AssignmentSerializer(many=True, read_only=True)

    consumer_id = serializers.IntegerField(write_only=True, required=False)
    assigned_to_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Problem
        fields = ['id', 'problem_id', 'title', 'description', 'category', 'priority',
                  'status', 'consumer', 'consumer_id', 'assigned_to', 'assigned_to_id',
                  'resolution_notes', 'resolved_at', 'resolved_by', 'created_at',
                  'updated_at', 'history', 'assignments']
        read_only_fields = ['id', 'problem_id', 'created_at', 'updated_at', 'resolved_at']

    def validate_title(self, value):
        return sanitize_user_html(value, max_length=200)

    def validate_description(self, value):
        return sanitize_user_html(value, max_length=5000)

    def validate_resolution_notes(self, value):
        return sanitize_user_html(value, max_length=5000)

    def validate_category(self, value):
        allowed = {c[0] for c in Problem.CATEGORY_CHOICES}
        if value not in allowed:
            raise serializers.ValidationError('Unknown category.')
        return value

    def validate_priority(self, value):
        allowed = {c[0] for c in Problem.PRIORITY_CHOICES}
        if value not in allowed:
            raise serializers.ValidationError('Unknown priority.')
        return value

    def create(self, validated_data):
        consumer_id = validated_data.pop('consumer_id', None)
        if consumer_id:
            from users.models import User
            validated_data['consumer'] = User.objects.get(id=consumer_id)

        problem = Problem.objects.create(**validated_data)

        ProblemHistory.objects.create(
            problem=problem,
            changed_by=self.context['request'].user,
            action='CREATED',
            notes=f'Problem created: {problem.title}',
        )
        return problem

    def update(self, instance, validated_data):
        old_status = instance.status
        new_status = validated_data.get('status', old_status)

        for attr, value in validated_data.items():
            if attr == 'assigned_to_id':
                if value:
                    from users.models import User
                    instance.assigned_to = User.objects.get(id=value)
                else:
                    instance.assigned_to = None
            elif attr != 'consumer_id':
                setattr(instance, attr, value)

        instance.save()

        if old_status != new_status:
            ProblemHistory.objects.create(
                problem=instance,
                changed_by=self.context['request'].user,
                action='STATUS_CHANGED',
                old_value=old_status,
                new_value=new_status,
            )

        if 'assigned_to_id' in validated_data:
            ProblemHistory.objects.create(
                problem=instance,
                changed_by=self.context['request'].user,
                action='ASSIGNED' if validated_data['assigned_to_id'] else 'UNASSIGNED',
                notes=f'Assigned to: {instance.assigned_to.username if instance.assigned_to else "Unassigned"}',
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
