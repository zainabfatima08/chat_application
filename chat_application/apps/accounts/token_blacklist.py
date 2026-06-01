from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from .models import TokenBlacklist
from django.utils import timezone
from datetime import timedelta
from datetime import datetime
from rest_framework_simplejwt.tokens import RefreshToken


class TokenBlacklistService:

    @staticmethod
    def add_to_blacklist(user, refresh_token):
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            token = RefreshToken(str(refresh_token))
            exp_timestamp = token.payload.get('exp')

            TokenBlacklist.objects.create(
                user=user,
                token=str(refresh_token),
                expires_at=datetime.fromtimestamp(exp_timestamp)
            )
            return True
        except Exception as e:
            print(f"Error adding token to blacklist: {e}")
            return False

    @staticmethod
    def is_token_blacklisted(user, token):
        return TokenBlacklist.objects.filter(
            user=user,
            token=str(token)
        ).exists()

    @staticmethod
    def clean_expired_tokens():
        now = timezone.now()
        TokenBlacklist.objects.filter(expires_at__lt=now).delete()

    @staticmethod
    def blacklist_all_user_tokens(user):
        outstanding_tokens = OutstandingToken.objects.filter(user_id=user.id)
        for token in outstanding_tokens:
            try:
                blacklist_entry = BlacklistedToken.objects.get_or_create(
                    token=token
                )
            except:
                pass

