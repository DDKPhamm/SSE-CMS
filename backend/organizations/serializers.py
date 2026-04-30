"""
Serializers for organizations app.
"""
from rest_framework import serializers
from .models import Organization, Domain


class DomainSerializer(serializers.ModelSerializer):
    """Serializer for Domain model."""
    
    class Meta:
        model = Domain
        fields = ['id', 'domain', 'is_primary']
        read_only_fields = ['id']


class OrganizationSerializer(serializers.ModelSerializer):
    """Serializer for Organization model."""
    domains = DomainSerializer(many=True, read_only=True)
    
    class Meta:
        model = Organization
        fields = ['id', 'name', 'schema_name', 'created_at', 'updated_at', 'domains']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_schema_name(self, value):
        """Validate schema name follows PostgreSQL naming rules."""
        if not value.replace('_', '').isalnum():
            raise serializers.ValidationError(
                "Schema name must contain only alphanumeric characters and underscores."
            )
        if len(value) > 63:
            raise serializers.ValidationError(
                "Schema name must be 63 characters or less."
            )
        return value.lower()

