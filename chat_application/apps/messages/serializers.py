from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Message, ReadReceipt, MessageAttachment, MessageReaction,
    MessagePin, MessageReport
)
from apps.accounts.serializers import UserSerializer
from apps.chat.models import ChatRoom
from .models import MessageSearch
import os

User = get_user_model()


class ReadReceiptSerializer(serializers.ModelSerializer):

    user = UserSerializer(read_only=True)

    class Meta:
        model = ReadReceipt
        fields = ['id', 'user', 'read_at']
        read_only_fields = ['id', 'read_at']


class MessageAttachmentSerializer(serializers.ModelSerializer):

    file_url = serializers.SerializerMethodField()
    file_size_mb = serializers.CharField(source='get_file_size_mb', read_only=True)

    class Meta:
        model = MessageAttachment
        fields = ['id', 'file', 'file_url', 'file_name', 'file_size', 'file_size_mb','file_type', 'attachment_type', 'width', 'height', 'duration']
        read_only_fields = ['id', 'uploaded_at']

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file:
            return request.build_absolute_uri(obj.file.url) if request else obj.file.url
        return None


class MessageReactionSerializer(serializers.ModelSerializer):

    user = UserSerializer(read_only=True)

    class Meta:
        model = MessageReaction
        fields = ['id', 'user', 'reaction', 'created_at']
        read_only_fields = ['id', 'created_at']


class MessageListSerializer(serializers.ModelSerializer):

    sender = UserSerializer(read_only=True)
    read_receipts_count = serializers.SerializerMethodField()
    reactions_count = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'room', 'sender', 'content', 'message_type',
            'file_url', 'is_edited', 'is_deleted', 'reply_to',
            'read_receipts_count', 'reactions_count', 'is_read',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'room', 'sender', 'created_at', 'updated_at']

    def get_read_receipts_count(self, obj):
        return obj.read_receipts.count()

    def get_reactions_count(self, obj):
        return obj.reactions.count()

    def get_is_read(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.read_receipts.filter(user=request.user).exists()
        return False

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file:
            return request.build_absolute_uri(obj.file.url) if request else obj.file.url
        elif obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class MessageDetailSerializer(serializers.ModelSerializer):

    sender = UserSerializer(read_only=True)
    attachments = MessageAttachmentSerializer(many=True, read_only=True)
    reactions = MessageReactionSerializer(many=True, read_only=True)
    read_receipts = ReadReceiptSerializer(many=True, read_only=True)
    reply_to_message = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    file_url = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'room', 'sender', 'content', 'message_type',
            'file', 'file_url', 'image', 'image_url', 'image_width', 'image_height',
            'is_edited', 'edited_at', 'is_deleted', 'deleted_at',
            'reply_to', 'reply_to_message', 'attachments', 'reactions',
            'read_receipts', 'is_read', 'can_edit', 'can_delete',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'room', 'sender', 'attachments', 'reactions',
            'read_receipts', 'created_at', 'updated_at', 'is_edited', 'edited_at'
        ]

    def get_reply_to_message(self, obj):
        if obj.reply_to:
            return MessageListSerializer(obj.reply_to, context=self.context).data
        return None

    def get_is_read(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.read_receipts.filter(user=request.user).exists()
        return False

    def get_can_edit(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.sender == request.user and not obj.is_deleted
        return False

    def get_can_delete(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.sender == request.user or request.user.is_staff
        return False

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file:
            return request.build_absolute_uri(obj.file.url) if request else obj.file.url
        return None

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class MessageCreateSerializer(serializers.ModelSerializer):

    attachments = MessageAttachmentSerializer(many=True, read_only=True)
    file_upload = serializers.FileField(write_only=True, required=False)
    image_upload = serializers.ImageField(write_only=True, required=False)
    reply_to_id = serializers.UUIDField(write_only=True, required=False)

    class Meta:
        model = Message
        fields = [
            'content', 'message_type', 'file_upload', 'image_upload',
            'reply_to_id', 'attachments'
        ]

    def validate(self, attrs):
        content = attrs.get('content', '').strip()
        file_upload = attrs.get('file_upload')
        image_upload = attrs.get('image_upload')

        if not content and not file_upload and not image_upload:
            raise serializers.ValidationError(
                'Either content or file must be provided'
            )

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        room_id = self.context.get('room_id')

        room = ChatRoom.objects.get(id=room_id)
        file_upload = validated_data.pop('file_upload', None)
        image_upload = validated_data.pop('image_upload', None)
        reply_to_id = validated_data.pop('reply_to_id', None)

        if image_upload:
            validated_data['message_type'] = 'image'
            validated_data['image'] = image_upload
        elif file_upload:
            validated_data['message_type'] = 'file'
            validated_data['file'] = file_upload

        validated_data['room'] = room
        validated_data['sender'] = request.user

        if reply_to_id:
            try:
                validated_data['reply_to'] = Message.objects.get(id=reply_to_id)
            except Message.DoesNotExist:
                pass

        message = Message.objects.create(**validated_data)

        MessageSearch.objects.create(
            message=message,
            room=room,
            sender=request.user,
            search_text=validated_data.get('content', '')
        )

        return message


class MessageUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Message
        fields = ['content']

    def update(self, instance, validated_data):
        instance.content = validated_data.get('content', instance.content)
        instance.mark_as_edited()
        return instance


class MessagePinSerializer(serializers.ModelSerializer):

    pinned_by = UserSerializer(read_only=True)
    message_preview = MessageListSerializer(source='message', read_only=True)

    class Meta:
        model = MessagePin
        fields = ['id', 'message_preview', 'pinned_by', 'pinned_at']
        read_only_fields = ['id', 'pinned_at']


class MessageReportSerializer(serializers.ModelSerializer):

    reported_by = UserSerializer(read_only=True)
    reviewed_by = UserSerializer(read_only=True)

    class Meta:
        model = MessageReport
        fields = [
            'id', 'message', 'reported_by', 'reason', 'description',
            'status', 'reviewed_by', 'review_notes', 'reported_at', 'reviewed_at'
        ]
        read_only_fields = [
            'id', 'reported_by', 'status', 'reviewed_by',
            'review_notes', 'reported_at', 'reviewed_at'
        ]


class MessageReportCreateSerializer(serializers.Serializer):

    message_id = serializers.UUIDField()
    reason = serializers.ChoiceField(choices=MessageReport.REPORT_REASON_CHOICES)
    description = serializers.CharField(required=False, allow_blank=True)


class BulkMessageDeleteSerializer(serializers.Serializer):

    message_ids = serializers.ListField(child=serializers.UUIDField())



