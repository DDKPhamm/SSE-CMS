"""
User views for authentication and user management (hardened).

# SECURITY FIX (file-level)
# Weakness IDs: W1, W2, W5
# Fix IDs:      F1, F2, F5
"""

import logging

from django.contrib.auth import get_user_model
from django_tenants.utils import tenant_context
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from organizations.models import Organization

from .serializers import (
    LoginSerializer,  # noqa: F401  (kept importable for backward compatibility)
    UserRegistrationSerializer,
    UserSerializer,
)
from .throttles import LoginRateThrottle


User = get_user_model()
logger = logging.getLogger('cms.security')


def _issue_tokens_for_user(user, schema_name):
    """Issue a JWT pair with the tenant_schema claim embedded.

    # SECURITY FIX
    # Weakness ID: W1
    # Fix ID:      F1 - Server-trusted tenant binding via JWT claim
    # STRIDE:      Spoofing, Information Disclosure
    # OWASP:       A01 Broken Access Control
    # CWE:         CWE-639
    # CIA:         Confidentiality, Integrity
    # ASVS:        V8.2 General Authorization; V3 Session Management
    # D3FEND:      D3-UAP User Authorization Policy
    """
    refresh = RefreshToken.for_user(user)
    refresh['tenant_schema'] = schema_name
    access = refresh.access_token
    access['tenant_schema'] = schema_name
    return {'refresh': str(refresh), 'access': str(access)}


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for user management."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return User.objects.all()

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        """Register a new user.

        # SECURITY FIX
        # Weakness ID: W2
        # Fix ID:      F2 - Registration cannot set privileged role
        # STRIDE:      Elevation of Privilege
        # OWASP:       A01 Broken Access Control (Mass Assignment)
        # CWE:         CWE-915 Mass Assignment
        # CIA:         Confidentiality, Integrity
        # ASVS:        V8.1 Access Control; V2.3 Registration Security
        # D3FEND:      D3-UAP User Authorization Policy
        """
        schema_name = request.headers.get('X-DTS-SCHEMA') or request.data.get('schema')
        if not schema_name:
            return Response(
                {'error': 'Tenant schema required. Provide X-DTS-SCHEMA header or schema in body.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            organization = Organization.objects.get(schema_name=schema_name)
        except Organization.DoesNotExist:
            logger.info('Registration attempted against unknown schema: %s', schema_name)
            return Response(
                {'error': 'Tenant not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        with tenant_context(organization):
            serializer = UserRegistrationSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            user = serializer.save()
            logger.info(
                'User registered: username=%s tenant=%s role=%s',
                user.username, schema_name, user.role,
            )
            return Response({
                'user': UserSerializer(user).data,
                'tokens': _issue_tokens_for_user(user, schema_name),
            }, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=['post'],
        permission_classes=[permissions.AllowAny],
        throttle_classes=[LoginRateThrottle],
    )
    def login(self, request):
        """Login and get JWT tokens.

        # SECURITY FIX
        # Weakness ID: W5 (rate limit), W1 (tenant binding)
        # Fix ID:      F5, F1
        # STRIDE:      Denial of Service, Spoofing
        # OWASP:       A07 Identification and Authentication Failures
        # CWE:         CWE-307, CWE-639
        # CIA:         Availability, Confidentiality
        # ASVS:        V6.2 Password Security; V4.2 API Rate Limiting; V16 Logging
        # D3FEND:      D3-RATA Rate-Based Access Throttling; D3-UAP
        """
        schema_name = request.headers.get('X-DTS-SCHEMA') or request.data.get('schema')
        if not schema_name:
            return Response(
                {'error': 'Tenant schema required. Provide X-DTS-SCHEMA header or schema in body.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            organization = Organization.objects.get(schema_name=schema_name)
        except Organization.DoesNotExist:
            logger.info('Login attempted against unknown schema: %s', schema_name)
            return Response(
                {'error': 'Invalid credentials.'},  # generic message, no user enumeration
                status=status.HTTP_401_UNAUTHORIZED,
            )

        username = request.data.get('username')
        password = request.data.get('password')
        if not username or not password:
            return Response(
                {'error': 'Must include "username" and "password".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with tenant_context(organization):
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                logger.warning(
                    'Failed login (unknown user): username=%s tenant=%s ip=%s',
                    username, schema_name, request.META.get('REMOTE_ADDR'),
                )
                return Response(
                    {'error': 'Invalid credentials.'},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            if not user.check_password(password) or not user.is_active:
                logger.warning(
                    'Failed login: username=%s tenant=%s ip=%s',
                    username, schema_name, request.META.get('REMOTE_ADDR'),
                )
                return Response(
                    {'error': 'Invalid credentials.'},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            logger.info(
                'Successful login: username=%s tenant=%s ip=%s',
                username, schema_name, request.META.get('REMOTE_ADDR'),
            )
            return Response({
                'user': UserSerializer(user).data,
                'tokens': _issue_tokens_for_user(user, schema_name),
            })
