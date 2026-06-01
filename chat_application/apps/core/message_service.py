from apps.messages.models import Message, ReadReceipt, MessageReaction
from apps.chat.models import ChatRoom
from django.db.models import Q
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class MessageService:

    @staticmethod
    def create_message(room, sender, content, message_type='text', **kwargs):
        try:
            message = Message.objects.create(
                room=room,
                sender=sender,
                content=content,
                message_type=message_type,
                **kwargs
            )

            logger.info(f"Message created: {message.id}")
            return message
        except Exception as e:
            logger.error(f"Error creating message: {e}")
            return None

    @staticmethod
    def get_room_messages(room, limit=30, offset=0):
        try:
            messages = Message.objects.filter(
                room=room,
                is_deleted=False
            ).order_by('-created_at')[offset:offset + limit]
            return messages
        except Exception as e:
            logger.error(f"Error getting room messages: {e}")
            return Message.objects.none()

    @staticmethod
    def mark_as_read(message, user):
        try:
            read_receipt, created = ReadReceipt.objects.get_or_create(
                message=message,
                user=user
            )
            message.update_read_count()
            return True
        except Exception as e:
            logger.error(f"Error marking message as read: {e}")
            return False

    @staticmethod
    def mark_room_messages_as_read(room, user):
        try:
            unread_messages = Message.objects.filter(
                room=room,
                is_deleted=False
            ).exclude(read_receipts__user=user)

            count = 0
            for message in unread_messages:
                ReadReceipt.objects.get_or_create(
                    message=message,
                    user=user
                )
                message.update_read_count()
                count += 1

            logger.info(f"Marked {count} messages as read")
            return count
        except Exception as e:
            logger.error(f"Error marking room messages as read: {e}")
            return 0

    @staticmethod
    def edit_message(message, new_content):
        try:
            message.content = new_content
            message.mark_as_edited()
            return True
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            return False

    @staticmethod
    def delete_message(message, deleted_by):
        try:
            message.soft_delete(deleted_by)
            logger.info(f"Message {message.id} deleted")
            return True
        except Exception as e:
            logger.error(f"Error deleting message: {e}")
            return False

    @staticmethod
    def add_reaction(message, user, reaction):
        try:
            reaction_obj, created = MessageReaction.objects.get_or_create(
                message=message,
                user=user,
                defaults={'reaction': reaction}
            )
            message.reaction_count = message.reactions.count()
            message.save(update_fields=['reaction_count'])
            return True
        except Exception as e:
            logger.error(f"Error adding reaction: {e}")
            return False

    @staticmethod
    def remove_reaction(message, user, reaction):
        try:
            MessageReaction.objects.filter(
                message=message,
                user=user,
                reaction=reaction
            ).delete()
            message.reaction_count = message.reactions.count()
            message.save(update_fields=['reaction_count'])
            return True
        except Exception as e:
            logger.error(f"Error removing reaction: {e}")
            return False

    @staticmethod
    def get_unread_count(room, user):
        try:
            return Message.objects.filter(
                room=room,
                is_deleted=False
            ).exclude(read_receipts__user=user).exclude(sender=user).count()
        except Exception as e:
            logger.error(f"Error getting unread count: {e}")
            return 0

    @staticmethod
    def search_messages(room, query, limit=50):
        try:
            messages = Message.objects.filter(
                room=room,
                is_deleted=False
            ).filter(
                Q(content__icontains=query) |
                Q(file_name__icontains=query)
            ).order_by('-created_at')[:limit]
            return messages
        except Exception as e:
            logger.error(f"Error searching messages: {e}")
            return Message.objects.none()

    @staticmethod
    def cleanup_old_messages(days=90):
        try:
            cutoff_date = timezone.now() - timezone.timedelta(days=days)
            deleted_count = Message.objects.filter(
                created_at__lt=cutoff_date,
                is_deleted=True
            ).delete()[0]
            logger.info(f"Deleted {deleted_count} old messages")
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up old messages: {e}")
            return 0

message_service = MessageService()