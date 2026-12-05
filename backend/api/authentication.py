"""Authenticate API requests with Supabase Auth access tokens.

The frontend signs users in with supabase-js and sends the session's access
token as `Authorization: Bearer <token>`. We verify the token's signature
against the project's public signing keys (JWKS) and map the Supabase user to
a Django user whose username is the Supabase user id (the token's `sub`).
"""

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

_jwks_client = None


def get_jwks_client():
    """Return a cached JWKS client for the configured Supabase project."""
    global _jwks_client
    if _jwks_client is None:
        if not settings.SUPABASE_URL:
            raise exceptions.AuthenticationFailed('Supabase Auth is not configured.')
        _jwks_client = jwt.PyJWKClient(
            f'{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json',
            cache_keys=True,
            lifespan=600,
        )
    return _jwks_client


def decode_supabase_token(token):
    """Verify a Supabase access token and return its claims."""
    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=['ES256', 'RS256'],
            audience='authenticated',
            issuer=f'{settings.SUPABASE_URL}/auth/v1',
            options={'require': ['exp', 'sub', 'aud', 'iss']},
        )
    except (jwt.PyJWTError, jwt.PyJWKClientError) as exc:
        raise exceptions.AuthenticationFailed('Invalid or expired token.') from exc


class SupabaseJWTAuthentication(authentication.BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).split()
        if not header or header[0].lower() != self.keyword.lower().encode():
            return None  # No bearer token: let other authenticators (or anonymous) handle it.
        if len(header) != 2:
            raise exceptions.AuthenticationFailed('Invalid Authorization header.')

        claims = decode_supabase_token(header[1].decode())
        user, _ = get_user_model().objects.get_or_create(username=claims['sub'])
        email = claims.get('email', '')
        if user.email != email:
            user.email = email
            user.save(update_fields=['email'])
        if not user.is_active:
            raise exceptions.AuthenticationFailed('User is inactive.')
        return user, claims

    def authenticate_header(self, request):
        return self.keyword
