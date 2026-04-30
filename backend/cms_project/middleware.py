"""
Custom middleware to handle tenant routing via header for development.
This allows the frontend to specify which tenant to use via X-DTS-SCHEMA header.
"""
from organizations.models import Organization, Domain


class TenantHeaderMiddleware:
    """
    Middleware to set tenant context based on X-DTS-SCHEMA header.
    This runs before TenantMainMiddleware to set the tenant from header.
    We modify the request's HTTP_HOST to use django-tenants' domain-based routing.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Check for tenant schema header
        schema_name = request.headers.get('X-DTS-SCHEMA')
        
        if schema_name:
            try:
                organization = Organization.objects.get(schema_name=schema_name)
                # Get the primary domain for this tenant
                domain = Domain.objects.filter(tenant=organization, is_primary=True).first()
                if domain:
                    # Modify the request's HTTP_HOST to use the tenant's domain
                    # This allows django-tenants' TenantMainMiddleware to recognize the tenant
                    request.META['HTTP_HOST'] = domain.domain
                    request.get_host = lambda: domain.domain
            except (Organization.DoesNotExist, Domain.DoesNotExist):
                pass  # Let django-tenants handle it normally
        
        response = self.get_response(request)
        return response

