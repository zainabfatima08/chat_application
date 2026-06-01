from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Notification, NotificationLog, NotificationPreference,
    UnreadNotificationCount, NotificationTemplate
)
from apps.accounts.serializers import UserSerializer
from apps.chat.serializers import ChatRoomListSerializer
from apps.messages.serializers import MessageListSerializer

User = get_user_model()


class NotificationLogSerializer(serializers.ModelSerializer):

    class Meta:
        model = NotificationLog
        fields = ['id', 'channel', 'status', 'recipient_email','error_message', 'created_at', 'sent_at', 'delivered_at']
        read_only_fields = [
            'id', 'created_at', 'sent_at', 'delivered_at'
        ]


class NotificationListSerializer(serializers.ModelSerializer):

    related_user = UserSerializer(read_only=True)
    related_room = ChatRoomListSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message','priority', 'is_read', 'related_user', 'related_room','action_url', 'created_at', 'read_at']
        read_only_fields = [
            'id', 'created_at', 'read_at'
        ]


class NotificationDetailSerializer(serializers.ModelSerializer):

    related_user = UserSerializer(read_only=True)
    related_room = ChatRoomListSerializer(read_only=True)
    related_message = MessageListSerializer(read_only=True)
    logs = NotificationLogSerializer(many=True, read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'description','priority', 'is_read', 'read_at', 'related_user', 'related_room','related_message', 'data', 'action_url', 'expires_at','logs', 'created_at', 'updated_at']
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'read_at', 'logs'
        ]


class NotificationCreateSerializer(serializers.ModelSerializer):

    related_user_id = serializers.UUIDField(write_only=True, required=False)
    related_room_id = serializers.UUIDField(write_only=True, required=False)
    related_message_id = serializers.UUIDField(write_only=True, required=False)

    class Meta:
        model = Notification
        fields = ['notification_type', 'title', 'message', 'description','priority', 'data', 'action_url', 'expires_at','related_user_id', 'related_room_id', 'related_message_id']

    def validate(self, attrs):
        notification_type = attrs.get('notification_type')

        if notification_type == 'message' and not attrs.get('related_message_id'):
            raise serializers.ValidationError(
                'related_message_id is required for message notifications'
            )
        elif notification_type == 'room_invite' and not attrs.get('related_room_id'):
            raise serializers.ValidationError(
                'related_room_id is required for room invite notifications'
            )

        return attrs


class NotificationPreferenceSerializer(serializers.ModelSerializer):

    class Meta:
        model = NotificationPreference
        fields = ['notifications_enabled', 'email_notifications', 'push_notifications','message_notifications', 'mention_notifications', 'reaction_notifications','room_invite_notifications', 'quiet_hours_enabled', 'quiet_hours_start','quiet_hours_end', 'sound_enabled', 'vibration_enabled','do_not_disturb', 'dnd_start', 'dnd_end', 'updated_at']
        read_only_fields = ['updated_at']


class UnreadNotificationCountSerializer(serializers.ModelSerializer):

    class Meta:
        model = UnreadNotificationCount
        fields = ['count', 'updated_at']
        read_only_fields = ['count', 'updated_at']


class NotificationTemplateSerializer(serializers.ModelSerializer):

    class Meta:
        model = NotificationTemplate
        fields = ['id', 'name', 'notification_type', 'title','message_template', 'description_template', 'priority','is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class BulkNotificationActionSerializer(serializers.Serializer):

    notification_ids = serializers.ListField(child=serializers.UUIDField())
    action = serializers.ChoiceField(choices=['mark_read', 'mark_unread', 'delete'])


class MarkNotificationAsReadSerializer(serializers.Serializer):

    notification_id = serializers.UUIDField()