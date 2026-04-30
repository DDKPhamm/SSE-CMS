"""
Custom DRF throttle classes.

# SECURITY FIX
# Weakness ID: W5
# Fix ID:      F5 - Rate limiting on authentication endpoints
# STRIDE:      Denial of Service, Spoofing
# OWASP:       A07 Identification and Authentication Failures
# CWE:         CWE-307 Improper Restriction of Excessive Authentication Attempts
# CIA:         Availability, Confidentiality
# ASVS:        V6.2 Password Security; V4.2 API Rate Limiting
# D3FEND:      D3-RATA Rate-Based Access Throttling
"""

from rest_framework.throttling import AnonRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    """Strict throttle for the login endpoint.

    Uses the 'login' scope defined in settings.REST_FRAMEWORK.DEFAULT_THROTTLE_RATES
    (currently 5 requests / minute / IP). This is the application-layer
    counterpart to the gateway-layer rate-limit promised in Part 2.4 D6.
    """

    scope = 'login'
