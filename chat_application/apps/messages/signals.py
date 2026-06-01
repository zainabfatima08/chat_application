from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Message, ReadReceipt, MessageReaction

@receiver(post_save, sender=ReadReceipt)
def update_message_read_count(sender, instance, created, **kwargs):
    if created:
        instance.message.update_read_count()


@receiver(post_delete, sender=ReadReceipt)
def update_message_read_count_on_delete(sender, instance, **kwargs):
    instance.message.update_read_count()


@receiver(post_save, sender=MessageReaction)
def update_message_reaction_count(sender, instance, created, **kwargs):
    if created:
        instance.message.reaction_count = instance.message.reactions.count()
        instance.message.save(update_fields=['reaction_count'])


@receiver(post_delete, sender=MessageReaction)
def update_message_reaction_count_on_delete(sender, instance, **kwargs):
    instance.message.reaction_count = instance.message.reactions.count()
    instance.message.save(update_fields=['reaction_count'])