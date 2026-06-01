from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import ChatRoom, RoomMember, RoomInvitation, RoomBlockedUser, UserStatus
from apps.accounts.serializers import UserSerializer
from apps.messages.models import Message, ReadReceipt
from apps.messages.serializers import MessageListSerializer
import uuid
from datetime import timedelta
from django.utils import timezone

User = get_user_model()

class RoomMemberSerializer(serializers.ModelSerializer):
    member = UserSerializer(read_only=True)
    member_id = serializers.PrimaryKeyRelatedField(queryset= User.objects.all(), write_only=True, source='member')

    class Meta:
        model = RoomMember
        fields = ['id', 'member', 'member_id', 'role', 'is_active', 'is_muted', 'joined_at', 'left_at']
        read_only_fields = ['id', 'member', 'joined_at', 'left_at']


class ChatRoomListSerializer(serializers.ModelSerializer):
    creator = UserSerializer(read_only=True)
    unread_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    other_user = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = ['id', 'name', 'room_type', 'description', 'avatar','creator', 'is_active', 'is_private', 'last_message_at','member_count', 'unread_count', 'last_message', 'other_user','created_at', 'updated_at']
        read_only_fields = ['id', 'creator', 'created_at', 'updated_at','member_count', 'unread_count', 'last_message']

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Message.objects.filter(room=obj).exclude(read_receipts__user = request.user).count()
        return 0

    def get_last_message(self, obj):
        last_message = Message.objects.filter(room=obj).order_by('-created_at').first()
        if last_message:
            return MessageListSerializer(last_message).data
        return None

    def get_other_user(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated and obj.room_type == 'direct':
            other= obj.get_other_user(request.user)
            if other:
                return UserSerializer(other).data
            return None

    def get_member_count(self, obj):
        return obj.members.count()


class ChatRoomDetailSerializer(serializers.ModelSerializer):

    creator = UserSerializer(read_only=True)
    members = RoomMemberSerializer(source='room_members', many=True, read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = [
            'id', 'name', 'room_type', 'description', 'avatar','creator', 'is_active', 'is_private', 'allow_member_add','allow_member_remove', 'last_message_at', 'members','member_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'creator', 'created_at', 'updated_at', 'members']

    def get_member_count(self, obj):
        return obj.members.count()


class RoomMembers:
    pass


class ChatRoomCreateSerializer(serializers.ModelSerializer):
    members = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), many=True, write_only=True)

    class Meta:
        model = ChatRoom
        fields = ['name', 'room_type', 'description', 'avatar','is_private', 'allow_member_add', 'allow_member_remove', 'members']

    def create(self, validated_data):
        members = validated_data.pop('members', [])
        request = self.context.get('request')

        validated_data['creator'] == request.user
        room = ChatRoom.objects.create(**validated_data)

        RoomMembers.objects.create(room=room, member=request.user, role='admin')

        for member in members:
            if member != request.user:
                room.add_member(member)

        return room


class RoomInvitationSerializer(serializers.ModelSerializer):

    invited_by = UserSerializer(read_only=True)
    invited_user = UserSerializer(read_only=True)
    room = ChatRoomListSerializer(read_only=True)

    class Meta:
        model = RoomInvitation
        fields = [
            'id', 'room', 'invited_by', 'invited_user',
            'status', 'invited_at', 'responded_at', 'expires_at'
        ]
        read_only_fields = [
            'id', 'invited_by', 'invited_at', 'responded_at', 'expires_at'
        ]


class RoomInvitationCreateSerializer(serializers.Serializer):

    room_id = serializers.UUIDField()
    invited_user_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True
    )

    def validate_room_id(self, value):
        try:
            ChatRoom.objects.get(id=value)
        except ChatRoom.DoesNotExist:
            raise serializers.ValidationError("Room not found")
        return value


class RoomInvitationActionSerializer(serializers.Serializer):

    action = serializers.ChoiceField(choices=['accept', 'reject'])


class UserStatusSerializer(serializers.ModelSerializer):

    user = UserSerializer(read_only=True)

    class Meta:
        model = UserStatus
        fields = ['user', 'is_online', 'is_typing', 'last_activity']
        read_only_fields = ['user', 'last_activity']


class BlockUserSerializer(serializers.Serializer):

    user_id = serializers.UUIDField()
    reason = serializers.CharField(required=False, allow_blank=True)


class RoomMemberUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = RoomMember
        fields = ['role', 'is_muted']


class CreateDirectMessageSerializer(serializers.Serializer):

    user_id = serializers.UUIDField()











