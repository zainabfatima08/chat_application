from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Notification, NotificationPreference, UnreadNotificationCount

User = get_user_model()

@receiver(post_save, sender=User)
def create_notification_preference(sender, instance, created, **kwargs):
    if created:
        NotificationPreference.objects.get_or_create(user=instance)
        UnreadNotificationCount.objects.get_or_create(user=instance)


@receiver(post_save, sender=Notification)
def update_unread_count(sender, instance, created, **kwargs):
    if created and not instance.is_read:
        UnreadNotificationCount.increment(instance.user)