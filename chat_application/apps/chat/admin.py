from django.contrib import admin
from .models import ChatRoom, RoomMember, RoomInvitation, RoomBlockedUser, UserStatus


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):

    list_display = ['name', 'room_type', 'creator', 'member_count', 'is_active', 'last_message_at']
    list_filter = ['room_type', 'is_active', 'is_private', 'created_at']
    search_fields = ['name', 'creator__username']
    readonly_fields = ['id', 'created_at', 'updated_at', 'member_count']

    fieldsets = (
        ('Basic Info', {'fields': ('id', 'name', 'room_type', 'description', 'avatar')}),
        ('Creator', {'fields': ('creator',)}),
        ('Status', {'fields': ('is_active', 'is_private')}),
        ('Settings', {'fields': ('allow_member_add', 'allow_member_remove')}),
        ('Metadata', {'fields': ('member_count', 'last_message_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(RoomMember)
class RoomMemberAdmin(admin.ModelAdmin):

    list_display = ['member', 'room', 'role', 'is_active', 'joined_at']
    list_filter = ['role', 'is_active', 'joined_at']
    search_fields = ['member__username', 'room__name']


@admin.register(RoomInvitation)
class RoomInvitationAdmin(admin.ModelAdmin):

    list_display = ['invited_user', 'room', 'status', 'invited_at']
    list_filter = ['status', 'invited_at']
    search_fields = ['invited_user__username', 'room__name']


@admin.register(RoomBlockedUser)
class RoomBlockedUserAdmin(admin.ModelAdmin):
    list_display = ['blocked_user', 'room', 'blocked_by', 'blocked_at']
    list_filter = ['blocked_at']
    search_fields = ['blocked_user__username', 'room__name']


@admin.register(UserStatus)
class UserStatusAdmin(admin.ModelAdmin):

    list_display = ['user', 'is_online', 'is_typing', 'last_activity']
    list_filter = ['is_online', 'is_typing']
    search_fields = ['user__username']
