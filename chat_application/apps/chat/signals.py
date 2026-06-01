from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import RoomMember, ChatRoom, UserStatus
from django.contrib.auth import get_user_model

User = get_user_model()

@receiver(post_save, sender=RoomMember)
def update_room_member_count(sender, instance, created, **kwargs):
    if created:
        instance.room_member_count = instance.room_members_count()
        instance.room.save(update_fields=['member_count'])

@receiver(post_delete, sender=RoomMember)
def update_room_member_count_on_delete(sender, instance, **kwargs):
    instance.room_member_count = instance.room_members.count()
    instance.room.save(update_fields=['member_count'])

@receiver(post_save, sender=User)
def create_user_status(sender, instance, created, **kwargs):
    if created:
        UserStatus.objects.get_or_create(user=instance)

