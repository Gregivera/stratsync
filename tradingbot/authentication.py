# tradingbot/authentication.py
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

User = get_user_model()

class SupabaseAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or 'Bearer ' not in auth_header:
            return None
        
        jwt_token = auth_header.split(' ')[1]
        
        try:
            # Verify JWT using Supabase's public key
            payload = jwt.decode(
                jwt_token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=['HS256'],
                audience='authenticated',
                issuer='supabase',
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token expired')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')
        
        # Get or create user in Django
        user_id = payload.get('sub')
        email = payload.get('email')
        
        user, created = User.objects.get_or_create(
            supabase_uuid=user_id,
            defaults={'username': email, 'email': email}
        )
        
        return (user, None)