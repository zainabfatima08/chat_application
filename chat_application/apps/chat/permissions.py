from rest_framework import permissions
from .models import RoomMember, ChatRoom


class IsRoomMember(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        return RoomMember.objects.filter(
            room=obj,
            member=request.user,
            is_active=True
        ).exists()


class IsRoomAdmin(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        return RoomMember.objects.filter(
            room=obj,
            member=request.user,
            role='admin',
            is_active=True
        ).exists()


class IsRoomModerator(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        return RoomMember.objects.filter(
            room=obj,
            member=request.user,
            role__in=['admin', 'moderator'],
            is_active=True
        ).exists()


class CanManageRoom(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        if RoomMember.objects.filter(
                room=obj,
                member=request.user,
                role='admin'
        ).exists():
            return True

        return obj.creator == request.user

