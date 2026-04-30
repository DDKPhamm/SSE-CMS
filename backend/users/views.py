"""
User views for authentication and user management.
"""
import logging

from django.contrib.auth import get_user_model
from django_tenants.utils import tenant_context
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from organizations.models import Organization

from .serializers import LoginSerializer, UserRegistrationSerializer, UserSerializer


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
        """Register a new user."""
        schema_name = request.headers.get('X-DTS-SCHEMA') or request.data.get('schema')
        if not schema_name:
            return Response(
                {'error': 'Tenant schema required. Provide X-DTS-SCHEMA header or schema in body.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            organization = Organization.objects.get(schema_name=schema_name)
        except Organization.DoesNotExist:
            return Response(
                {'error': 'Tenant not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        with tenant_context(organization):
            serializer = UserRegistrationSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            user = serializer.save()
            return Response({
                'user': UserSerializer(user).data,
                'tokens': _issue_tokens_for_user(user, schema_name),
            }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        """Login and get JWT tokens."""
        schema_name = request.headers.get('X-DTS-SCHEMA') or request.data.get('schema')
        if not schema_name:
            return Response(
                {'error': 'Tenant schema required. Provide X-DTS-SCHEMA header or schema in body.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            organization = Organization.objects.get(schema_name=schema_name)
        except Organization.DoesNotExist:
            return Response(
                {'error': 'Invalid credentials.'},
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
                return Response(
                    {'error': 'Invalid credentials.'},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            if not user.check_password(password) or not user.is_active:
                return Response(
                    {'error': 'Invalid credentials.'},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            return Response({
                'user': UserSerializer(user).data,
                'tokens': _issue_tokens_for_user(user, schema_name),
            })
