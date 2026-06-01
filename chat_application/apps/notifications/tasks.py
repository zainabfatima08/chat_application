from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from .firebase_service import FirebaseService
from datetime import timedelta
from apps.messages.models import Message
from apps.chat.models import RoomMember, RoomInvitation
import logging

from .models import (
    Notification, NotificationLog, NotificationPreference,
    UnreadNotificationCount
)
from apps.accounts.models import DeviceToken

logger = logging.getLogger(__name__)
from django.contrib.auth import get_user_model
User = get_user_model()

@shared_task
def send_email_notification(notification_id):
    try:
        notification = Notification.objects.get(id=notification_id)
        user = notification.user

        try:
            pref = user.notification_preference
            if not pref.email_notifications:
                return False
        except:
            pass

        subject = notification.title
        message = notification.message
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email]

        send_mail(subject, message, from_email, recipient_list, fail_silently=False)

        NotificationLog.objects.create(
            notification=notification,
            channel='email',
            status='sent',
            recipient_email=user.email,
            sent_at=timezone.now()
        )

        logger.info(f"Email notification sent to {user.username}")
        return True

    except Exception as e:
        logger.error(f"Error sending email notification: {e}")
        return False


@shared_task
def send_push_notification(notification_id):
    try:

        notification = Notification.objects.get(id=notification_id)
        user = notification.user

        try:
            pref = user.notification_preference
            if not pref.push_notifications:
                return False
        except:
            pass

        device_tokens = DeviceToken.objects.filter(user=user, is_active=True)

        firebase = FirebaseService()
        sent_count = 0

        for device in device_tokens:
            success = firebase.send_notification(
                device_token=device.token,
                title=notification.title,
                body=notification.message,
                data=notification.data,
                notification_id=str(notification.id)
            )

            if success:
                NotificationLog.objects.create(
                    notification=notification,
                    channel='push',
                    status='sent',
                    recipient_device_token=device.token,
                    sent_at=timezone.now()
                )
                sent_count += 1
            else:
                NotificationLog.objects.create(
                    notification=notification,
                    channel='push',
                    status='failed',
                    recipient_device_token=device.token,
                    error_message='Firebase delivery failed'
                )

        logger.info(f"Push notification sent to {sent_count} devices")
        return sent_count > 0

    except Exception as e:
        logger.error(f"Error sending push notification: {e}")
        return False


@shared_task
def clean_expired_notifications():
    try:
        expired = Notification.objects.filter(
            is_expired=True,
            created_at__lt=timezone.now() - timedelta(days=30)
        )

        count = expired.count()
        expired.delete()

        logger.info(f"Cleaned {count} expired notifications")
        return count

    except Exception as e:
        logger.error(f"Error cleaning expired notifications: {e}")
        return 0


@shared_task
def mark_expired_notifications():
    try:
        now = timezone.now()
        expired = Notification.objects.filter(
            expires_at__lt=now,
            is_expired=False
        )

        count = expired.update(is_expired=True)
        logger.info(f"Marked {count} notifications as expired")
        return count

    except Exception as e:
        logger.error(f"Error marking expired notifications: {e}")
        return 0


@shared_task
def recalculate_unread_count(user_id):
    try:

        user = User.objects.get(id=user_id)
        unread_count = Notification.objects.filter(
            user=user,
            is_read=False
        ).count()

        UnreadNotificationCount.objects.update_or_create(
            user=user,
            defaults={'count': unread_count}
        )

        return unread_count

    except Exception as e:
        logger.error(f"Error recalculating unread count: {e}")
        return 0


@shared_task
def send_message_notification(message_id):
    try:

        message = Message.objects.get(id=message_id)
        room = message.room
        sender = message.sender

        room_members = RoomMember.objects.filter(
            room=room,
            is_active=True
        ).exclude(member=sender)

        for member_obj in room_members:
            user = member_obj.member

            try:
                pref = user.notification_preference
                if not pref.message_notifications:
                    continue
            except:
                pass

            notification = Notification.objects.create(
                user=user,
                notification_type='message',
                title=f"New message from {sender.get_full_name()}",
                message=message.content[:100],
                related_user=sender,
                related_room=room,
                related_message=message,
                priority='normal'
            )

            send_email_notification.delay(str(notification.id))
            send_push_notification.delay(str(notification.id))

            UnreadNotificationCount.increment(user)

        logger.info(f"Message notifications sent for message {message_id}")
        return True

    except Exception as e:
        logger.error(f"Error sending message notification: {e}")
        return False


@shared_task
def send_room_invitation_notification(invitation_id):

    try:

        invitation = RoomInvitation.objects.get(id=invitation_id)

        notification = Notification.objects.create(
            user=invitation.invited_user,
            notification_type='room_invite',
            title=f"Invitation to join {invitation.room.name}",
            message=f"{invitation.invited_by.get_full_name()} invited you to join",
            related_user=invitation.invited_by,
            related_room=invitation.room,
            priority='high'
        )

        send_email_notification.delay(str(notification.id))
        send_push_notification.delay(str(notification.id))

        UnreadNotificationCount.increment(invitation.invited_user)

        logger.info(f"Invitation notification sent for invitation {invitation_id}")
        return True

    except Exception as e:
        logger.error(f"Error sending invitation notification: {e}")
        return False


@shared_task
def retry_failed_notifications():
    try:
        failed_logs = NotificationLog.objects.filter(
            status='failed',
            retry_count__lt=3
        )

        retry_count = 0
        for log in failed_logs:
            if log.channel == 'email':
                success = send_email_notification(str(log.notification.id))
            elif log.channel == 'push':
                success = send_push_notification(str(log.notification.id))
            else:
                success = False

            if success:
                log.retry_count += 1
                log.save()
                retry_count += 1

        logger.info(f"Retried {retry_count} failed notifications")
        return retry_count

    except Exception as e:
        logger.error(f"Error retrying failed notifications: {e}")
        return 0