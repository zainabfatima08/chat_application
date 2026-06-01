from rest_framework import permissions
from apps.chat.models import RoomMember


class CanReadMessage(permissions.BasePermission):

    def has_permission(self, request, view):
        room_id = view.kwargs.get('room_id')
        if not room_id:
            return False

        return RoomMember.objects.filter(
            room_id=room_id,
            member=request.user,
            is_active=True
        ).exists()


class IsMessageOwnerOrAdmin(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        if obj.sender == request.user:
            return True

        return RoomMember.objects.filter(
            room=obj.room,
            member=request.user,
            role='admin'
        ).exists()