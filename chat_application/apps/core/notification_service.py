from apps.notifications.models import Notification, NotificationPreference
from apps.notifications.tasks import (
    send_email_notification,
    send_push_notification,
    send_message_notification
)
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    @staticmethod
    def create_notification(user, notification_type, title, message, **kwargs):
        try:
            try:
                pref = user.notification_preference
                if not pref.notifications_enabled:
                    return None
            except:
                pass

            notification = Notification.objects.create(
                user=user,
                notification_type=notification_type,
                title=title,
                message=message,
                **kwargs
            )

            logger.info(f"Notification created: {notification.id}")
            return notification

        except Exception as e:
            logger.error(f"Error creating notification: {e}")
            return None

    @staticmethod
    def send_notification(notification):
        try:
            send_email_notification.delay(str(notification.id))

            send_push_notification.delay(str(notification.id))

            return True
        except Exception as e:
            logger.error(f"Error sending notification: {e}")
            return False

    @staticmethod
    def notify_message(message):
        try:
            send_message_notification.delay(str(message.id))
            return True
        except Exception as e:
            logger.error(f"Error notifying message: {e}")
            return False

    @staticmethod
    def mark_as_read(notification):
        try:
            notification.mark_as_read()
            return True
        except Exception as e:
            logger.error(f"Error marking notification as read: {e}")
            return False

    @staticmethod
    def bulk_mark_as_read(user, notification_ids):
        try:
            notifications = Notification.objects.filter(
                id__in=notification_ids,
                user=user
            )
            for notification in notifications:
                notification.mark_as_read()
            return True
        except Exception as e:
            logger.error(f"Error marking notifications as read: {e}")
            return False

    @staticmethod
    def cleanup_expired_notifications():
        try:
            expired = Notification.objects.filter(
                is_expired=True,
                created_at__lt=timezone.now() - timedelta(days=30)
            )
            count = expired.delete()[0]
            logger.info(f"Cleaned {count} expired notifications")
            return count
        except Exception as e:
            logger.error(f"Error cleaning expired notifications: {e}")
            return 0

notification_service = NotificationService()