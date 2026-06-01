from apps.chat.models import UserStatus
from apps.accounts.models import CustomUser
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class PresenceService:
    @staticmethod
    def set_online(user):
        try:
            user.mark_online()

            status, created = UserStatus.objects.get_or_create(user=user)
            status.is_online = True
            status.save(update_fields=['is_online'])

            logger.info(f"User {user.username} marked as online")
            return True
        except Exception as e:
            logger.error(f"Error setting user online: {e}")
            return False

    @staticmethod
    def set_offline(user):
        try:
            user.mark_offline()

            status, created = UserStatus.objects.get_or_create(user=user)
            status.is_online = False
            status.save(update_fields=['is_online'])

            logger.info(f"User {user.username} marked as offline")
            return True
        except Exception as e:
            logger.error(f"Error setting user offline: {e}")
            return False

    @staticmethod
    def get_online_users():
        try:
            return CustomUser.objects.filter(is_online=True)
        except Exception as e:
            logger.error(f"Error getting online users: {e}")
            return CustomUser.objects.none()

    @staticmethod
    def get_user_status(user):
        try:
            status, created = UserStatus.objects.get_or_create(user=user)
            return {
                'user_id': str(user.id),
                'username': user.username,
                'is_online': status.is_online,
                'is_typing': status.is_typing,
                'last_activity': status.last_activity.isoformat(),
            }
        except Exception as e:
            logger.error(f"Error getting user status: {e}")
            return None

    @staticmethod
    def set_typing(user, is_typing=True):
        try:
            status, created = UserStatus.objects.get_or_create(user=user)
            status.is_typing = is_typing
            if is_typing:
                from django.utils import timezone
                status.typing_started_at = timezone.now()
            else:
                status.typing_started_at = None
            status.save()
            return True
        except Exception as e:
            logger.error(f"Error setting typing status: {e}")
            return False

    @staticmethod
    def update_last_activity(user):
        try:
            user.last_seen = timezone.now()
            user.save(update_fields=['last_seen'])

            status, created = UserStatus.objects.get_or_create(user=user)
            status.last_activity = timezone.now()
            status.save(update_fields=['last_activity'])

            return True
        except Exception as e:
            logger.error(f"Error updating last activity: {e}")
            return False

presence_service = PresenceService()