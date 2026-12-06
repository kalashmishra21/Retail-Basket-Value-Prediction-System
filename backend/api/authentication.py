from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth import get_user_model


class APIKeyAuthentication(BaseAuthentication):
    """Accept a user's active key in the X-API-Key header."""

    def authenticate(self, request):
        key = request.headers.get('X-API-Key')
        if key is None:
            return None
        if not key.startswith('ro_live_') or len(key) != 36:
            raise AuthenticationFailed('Invalid API key.')
        user = get_user_model().objects.filter(api_key=key, is_active=True).first()
        if user is None:
            raise AuthenticationFailed('Invalid API key.')
        return (user, None)
