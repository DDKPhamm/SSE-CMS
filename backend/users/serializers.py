"""
Serializers for users app (hardened).

# SECURITY FIX
# Weakness ID: W2
# Fix ID:      F2 - Prevent role mass-assignment on self-registration
# STRIDE:      Elevation of Privilege, Tampering
# OWASP:       A01 Broken Access Control (Mass Assignment)
# CWE:         CWE-915 Improperly Controlled Modification of Dynamically-Determined
#              Object Attributes; CWE-284 Improper Access Control
# CIA:         Confidentiality, Integrity
# ASVS:        V8.1 Access Control Architecture; V2.3 Registration Security
# D3FEND:      D3-UAP User Authorization Policy
"""

import re

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User


SELF_REGISTRATION_ALLOWED_ROLES = {'CONSUMER'}

USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_.@+-]{3,150}$')


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role',
                  'phone_number', 'date_joined', 'is_active']
        read_only_fields = ['id', 'date_joined', 'role', 'is_active']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Registration serializer that CANNOT escalate privileges.

    - `role` is not writable. Self-registration always produces a CONSUMER.
    - Password strength is validated against the Django validator stack
      (12-char minimum is configured in settings).
    """

    password = serializers.CharField(write_only=True, min_length=12, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, min_length=12, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm',
                  'first_name', 'last_name', 'phone_number']

    def validate_username(self, value):
        if not USERNAME_PATTERN.fullmatch(value):
            raise serializers.ValidationError(
                'Username must be 3-150 characters and contain only letters, digits or _.@+-'
            )
        return value

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError('Passwords do not match.')
        try:
            validate_password(attrs['password'])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        # SECURITY FIX F2 - force role server-side regardless of any client input.
        validated_data['role'] = 'CONSUMER'
        user = User.objects.create_user(password=password, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login (left for backward compatibility)."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials.')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled.')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include "username" and "password".')

        return attrs
