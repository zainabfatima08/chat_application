from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import datetime
from apps.common.models import TimestampedModel
from apps.chat.models import ChatRoom
from apps.messages.models import Message
import uuid

User = get_user_model()


class Notification(TimestampedModel):

    NOTIFICATION_TYPE_CHOICES = [
        ('message', 'New Message'),
        ('room_invite', 'Room Invitation'),
        ('room_mention', 'Room Mention'),
        ('friend_request', 'Friend Request'),
        ('message_reaction', 'Message Reaction'),
        ('message_reply', 'Message Reply'),
        ('typing', 'Typing Indicator'),
        ('user_online', 'User Online'),
        ('system', 'System Message'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete = models.CASCADE, related_name='notifications')

    notification_type = models.CharField(max_length=50, choices = NOTIFICATION_TYPE_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    description = models.TextField(blank=True, null=True)

    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal')
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)

    related_user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='notifications_about_user')
    related_room = models.ForeignKey(ChatRoom, on_delete=models.SET_NULL, blank=True, null=True, related_name='notifications')
    related_message = models.ForeignKey(Message, on_delete=models.SET_NULL, blank=True, null=True, related_name='notifications')

    data = models.JSONField(default =dict, blank=True)
    action_url = models.CharField(max_length=255, blank=True, null=True)

    expires_at = models.DateTimeField(blank=True, null=True)
    is_expired = models.BooleanField(default=False)

    class Meta:
        db_table = 'notifications_notification'
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['notification_type']),
            models.Index(fields=['is_expired']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.notification_type}"

    def mark_as_read(self):
        if not self.is_read:
            self.is_read=True
            self.read_at=timezone.now()
            self.save(update_fields=['is_read', 'read_at'])

    def mark_as_unread(self):
        self.is_read=False
        self.read_at=None
        self.save(update_fields=['is_read', 'read_at'])

    def check_expiry(self):
        if self.expires_at:
            if timezone.now()> self.expires_at:
                self.is_expired=True
                self.save(update_fields=['is_expired'])
                return True
            return False

    def get_related_data(self):
        data = {
            'id': str(self.id),
            'type': self.notification_type,
            'title': self.title,
            'message': self.message,
        }

        if self.related_user:
            data['related_user'] = {
                'id': str(self.related_user.id),
                'username': self.related_user.username,
                'avatar': self.related_user.get_avatar_url()
            }

        if self.related_room:
            data['related_room'] = {
                'id': str(self.related_room.id),
                'name': self.related_room.name,
            }

        if self.related_message:
            data['related_message'] = {
                'id': str(self.related_message.id),
                'content': self.related_message.content[:100],
            }

        return data


class NotificationLog(models.Model):

    DELIVERY_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
        ('bounced', 'Bounced'),
    ]

    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('push', 'Push Notification'),
        ('sms', 'SMS'),
        ('in_app', 'In-App'),
        ('webhook', 'Webhook'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name='logs')

    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)
    status = models.CharField(max_length=20, choices=DELIVERY_STATUS_CHOICES, default='pending')

    recipient_email = models.EmailField(blank=True, null=True)
    recipient_phone = models.CharField(max_length=20, blank=True, null=True)
    recipient_device_token = models.CharField(max_length=500, blank=True, null=True)

    error_message = models.TextField(blank=True, null=True)
    error_code = models.CharField(max_length=50, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    retry_count = models.IntegerField(default=0)
    last_retry_at = models.DateTimeField(blank=True, null=True)

    external_id = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'notifications_notification_log'
        verbose_name = _('Notification Log')
        verbose_name_plural = _('Notification Logs')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['notification', 'status']),
            models.Index(fields=['channel', 'status']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"Log - {self.notification.id} via {self.channel}"


class NotificationPreference(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preference')

    notifications_enabled = models.BooleanField(default=True)
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)

    message_notifications = models.BooleanField(default=True)
    mention_notifications = models.BooleanField(default=True)
    reaction_notifications = models.BooleanField(default=True)
    room_invite_notifications = models.BooleanField(default=True)

    quiet_hours_enabled = models.BooleanField(default=False)
    quiet_hours_start = models.TimeField(blank=True, null=True)
    quiet_hours_end = models.TimeField(blank=True, null=True)

    sound_enabled = models.BooleanField(default=True)
    vibration_enabled = models.BooleanField(default=True)

    do_not_disturb = models.BooleanField(default=False)
    dnd_start = models.DateTimeField(blank=True, null=True)
    dnd_end = models.DateTimeField(blank=True, null=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notifications_notification_preference'
        verbose_name = _('Notification Preference')
        verbose_name_plural = _('Notification Preferences')

    def __str__(self):
        return f"Preferences for {self.user.username}"

    def should_notify(self, notification_type):
        if not self.notifications_enabled:
            return False

        if self.do_not_distrub:
            now=timezone.now()
            if self.dnd_start and self.dnd_end:
                if self.dnd_start <= now <= self.dnd_end:
                    return False

            if self.quiet_hours_enabled:
                now = datetime.now().time()
                if self.quiet_hours_start and self.quiet_hours_end:
                    if self.quiet_hours_start <= now <= self.quiet_hours_end:
                        return False

                if notification_type == 'message':
                    return self.message_notifications
                elif notification_type == 'mention':
                    return self.mention_notifications
                elif notification_type == 'reaction':
                    return self.reaction_notifications
                elif notification_type == 'room_invite':
                    return self.room_invite_notifications

                return True


class UnreadNotificationCount(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='unread_notification_count')
    count = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notifications_unread_count'

    def __str__(self):
        return f"{self.user.username} - {self.count} unread"

    @classmethod
    def get_count(cls, user):
        obj, created = cls.objects.get_or_create(user=user)
        if created:
            obj.count += NotificationPreference.objects.filter(user=user, is_read=False).count()
            obj.save()
        return obj.count

    @classmethod
    def increment(cls, user):
        obj, created = cls.objects.get_or_create(user=user)
        obj.count = max(0, obj.count + 1)
        obj.save()

    @classmethod
    def decrement(cls, user):
        obj, created = cls.objects.get_or_create(user=user)
        obj.count = max(0, obj.count - 1)
        obj.save()


class NotificationTemplate(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    notification_type = models.CharField(max_length=50)

    title = models.CharField(max_length=255)
    message_template = models.TextField()  # Can use {variable} for substitution
    description_template = models.TextField(blank=True, null=True)

    priority = models.CharField(max_length=20, default='normal')

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notifications_notification_template'
        verbose_name = _('Notification Template')
        verbose_name_plural = _('Notification Templates')

    def __str__(self):
        return self.name

    def render(self, context):
        try:
            title = self.title.format(**context)
            message = self.message_template.format(**context)
            description = self.description_template.format(**context) if self.description_template else ""
            return {
                'title': title,
                'message': message,
                'description': description
            }
        except KeyError as e:
            return {
                'title': self.title,
                'message': self.message_template,
                'description': self.description_template or ""
            }






















