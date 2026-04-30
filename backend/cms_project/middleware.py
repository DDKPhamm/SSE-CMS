"""
Tenant-routing middleware.

# SECURITY FIX
# Weakness ID: W1
# Fix ID:      F1 - Server-trusted tenant binding (JWT claim)
# STRIDE:      Spoofing, Information Disclosure, Elevation of Privilege
# OWASP:       A01 Broken Access Control
# CWE:         CWE-639 Authorization Bypass Through User-Controlled Key
#              CWE-863 Incorrect Authorization
# CIA:         Confidentiality, Integrity
# ASVS:        V8.2 General Authorization; V8.4 Other Authorization Considerations
# D3FEND:      D3-UAP User Authorization Policy; D3-AUT Authentication
"""

import logging

from django.http import JsonResponse
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from organizations.models import Organization, Domain


logger = logging.getLogger('cms.security')


PUBLIC_TENANT_HINT_PATHS = (
    '/api/auth/users/register/',
    '/api/auth/users/login/',
    '/api/auth/token/',
    '/api/auth/token/refresh/',
)


def _route_to_tenant(request, schema_name):
    """Rewrite HTTP_HOST so django-tenants routes into the named schema.

    Returns True on success, False if the schema is unknown.
    """
    try:
        organization = Organization.objects.get(schema_name=schema_name)
        domain = Domain.objects.filter(tenant=organization, is_primary=True).first()
        if not domain:
            return False
        request.META['HTTP_HOST'] = domain.domain
        request.get_host = lambda: domain.domain
        return True
    except Organization.DoesNotExist:
        return False


class SecureTenantMiddleware:
    """Tenant-routing middleware that enforces server-trusted tenant binding.

    Behaviour:

    1. If the request carries a valid Bearer JWT, the tenant schema is read
       from the `tenant_schema` claim embedded at token-issue time.
       If the legacy `X-DTS-SCHEMA` header is also present, it must match the
       JWT claim exactly; a mismatch is rejected with HTTP 403.
    2. If the request has no JWT (i.e. login / registration), the
       `X-DTS-SCHEMA` header is still accepted as a hint, but only for the
       whitelisted public paths above. All other paths require a JWT.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self._jwt_auth = JWTAuthentication()

    def __call__(self, request):
        claim_schema = self._extract_jwt_tenant(request)
        header_schema = request.headers.get('X-DTS-SCHEMA')

        if claim_schema:
            if header_schema and header_schema != claim_schema:
                logger.warning(
                    'Tenant mismatch blocked: JWT claim=%s, header=%s, path=%s',
                    claim_schema, header_schema, request.path,
                )
                return JsonResponse(
                    {'detail': 'Tenant mismatch between token and request.'},
                    status=403,
                )
            _route_to_tenant(request, claim_schema)
        elif header_schema:
            if not any(request.path.startswith(p) for p in PUBLIC_TENANT_HINT_PATHS):
                logger.warning(
                    'Unauthenticated tenant hint on protected path: %s',
                    request.path,
                )
                return JsonResponse(
                    {'detail': 'Authentication required before tenant selection.'},
                    status=401,
                )
            if not _route_to_tenant(request, header_schema):
                pass

        return self.get_response(request)

    def _extract_jwt_tenant(self, request):
        """Return the tenant_schema claim from a valid Bearer JWT, or None."""
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.lower().startswith('bearer '):
            return None
        try:
            raw_token = auth_header.split(' ', 1)[1]
            validated = self._jwt_auth.get_validated_token(raw_token)
        except (InvalidToken, TokenError, IndexError):
            return None
        return validated.get('tenant_schema')
