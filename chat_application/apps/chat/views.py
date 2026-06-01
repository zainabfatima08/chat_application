from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from django.utils import timezone
from .models import ChatRoom, RoomMember, RoomInvitation, RoomBlockedUser, UserStatus
from .serializers import (
    ChatRoomListSerializer, ChatRoomDetailSerializer, ChatRoomCreateSerializer,
    RoomMemberSerializer, RoomInvitationSerializer, RoomInvitationCreateSerializer,
    RoomInvitationActionSerializer, UserStatusSerializer, BlockUserSerializer,
    RoomMemberUpdateSerializer, CreateDirectMessageSerializer
)
from .permissions import IsRoomMember, IsRoomAdmin, CanManageRoom
from .filters import RoomFilter
from apps.accounts.serializers import UserSerializer

from django.contrib.auth import get_user_model
from datetime import timedelta

User = get_user_model()


class ChatRoomViewSet(viewsets.ModelViewSet):
    queryset = ChatRoom.objects.all()
    permission_classes = [IsAuthenticated]
    filterset_class = RoomFilter

    def get_serializer_class(self):
        if self.action == 'create':
            return ChatRoomCreateSerializer
        elif self.action == 'retrieve':
            return ChatRoomDetailSerializer
        return ChatRoomListSerializer

    def get_queryset(self):
        user = self.request.user
        return ChatRoom.objects.filter(
            Q(room_members__member=user) | Q(creator=user)
        ).distinct().order_by('-last_message_at')

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)

    @action(detail=False, methods=['get'])
    def my_rooms(self, request):
        rooms = self.get_queryset()
        serializer = ChatRoomListSerializer(
            rooms,
            many=True,
            context={'request': request}
        )
        return Response({
            'success': True,
            'rooms': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def create_direct_message(self, request):
        serializer = CreateDirectMessageSerializer(data=request.data)
        if serializer.is_valid():
            try:
                other_user = User.objects.get(id=serializer.validated_data['user_id'])
                room, created = ChatRoom.get_or_create_direct_room(request.user, other_user)

                room_serializer = ChatRoomDetailSerializer(room, context={'request': request})
                return Response({
                    'success': True,
                    'message': 'Direct message created' if created else 'Direct message retrieved',
                    'room': room_serializer.data
                }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
            except User.DoesNotExist:
                return Response({
                    'success': False,
                    'error': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        room = self.get_object()

        if RoomMember.objects.filter(room=room, member=request.user).exists():
            return Response({
                'success': False,
                'error': 'Already a member of this room'
            }, status=status.HTTP_400_BAD_REQUEST)

        if room.is_private:
            return Response({
                'success': False,
                'error': 'Cannot join private room without invitation'
            }, status=status.HTTP_403_FORBIDDEN)

        room.add_member(request.user)
        serializer = ChatRoomDetailSerializer(room, context={'request': request})
        return Response({
            'success': True,
            'message': 'Joined room successfully',
            'room': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        room = self.get_object()

        try:
            member = RoomMember.objects.get(room=room, member=request.user)
            member.left_at = timezone.now()
            member.is_active = False
            member.save()

            return Response({
                'success': True,
                'message': 'Left room successfully'
            }, status=status.HTTP_200_OK)
        except RoomMember.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Not a member of this room'
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        room = self.get_object()
        permission = IsRoomMember()
        if not permission.has_object_permission(request, self, room):
            return Response({
                'success': False,
                'error': 'Not a member of this room'
            }, status=status.HTTP_403_FORBIDDEN)

        members = RoomMember.objects.filter(room=room, is_active=True)
        serializer = RoomMemberSerializer(members, many=True)
        return Response({
            'success': True,
            'members': serializer.data,
            'count': members.count()
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def add_members(self, request, pk=None):
        room = self.get_object()
        permission = IsRoomAdmin()
        if not permission.has_object_permission(request, self, room):
            return Response({
                'success': False,
                'error': 'Only admins can add members'
            }, status=status.HTTP_403_FORBIDDEN)

        user_ids = request.data.get('user_ids', [])
        added_members = []

        for user_id in user_ids:
            try:
                user = User.objects.get(id=user_id)
                room.add_member(user)
                added_members.append(UserSerializer(user).data)
            except User.DoesNotExist:
                pass

        return Response({
            'success': True,
            'message': f'Added {len(added_members)} members',
            'members': added_members
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def remove_member(self, request, pk=None):
        room = self.get_object()
        permission = IsRoomAdmin()
        if not permission.has_object_permission(request, self, room):
            return Response({
                'success': False,
                'error': 'Only admins can remove members'
            }, status=status.HTTP_403_FORBIDDEN)

        user_id = request.data.get('user_id')
        try:
            user = User.objects.get(id=user_id)
            room.remove_member(user)
            return Response({
                'success': True,
                'message': 'Member removed successfully'
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get', 'put'])
    def settings(self, request, pk=None):
        room = self.get_object()
        permission = IsRoomAdmin()
        if not permission.has_object_permission(request, self, room):
            return Response({
                'success': False,
                'error': 'Only admins can change settings'
            }, status=status.HTTP_403_FORBIDDEN)

        if request.method == 'PUT':
            serializer = ChatRoomDetailSerializer(
                room,
                data=request.data,
                partial=True,
                context={'request': request}
            )
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'success': True,
                    'message': 'Settings updated',
                    'room': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'success': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = ChatRoomDetailSerializer(room, context={'request': request})
        return Response({
            'success': True,
            'settings': serializer.data
        }, status=status.HTTP_200_OK)


class RoomInvitationViewSet(viewsets.ModelViewSet):

    queryset = RoomInvitation.objects.all()
    serializer_class = RoomInvitationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RoomInvitation.objects.filter(invited_user=self.request.user)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        invitations = self.get_queryset().filter(status='pending')
        serializer = RoomInvitationSerializer(invitations, many=True)
        return Response({
            'success': True,
            'invitations': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        invitation = self.get_object()

        if invitation.invited_user != request.user:
            return Response({
                'success': False,
                'error': 'Not authorized'
            }, status=status.HTTP_403_FORBIDDEN)
        if invitation.accept():
            serializer = RoomInvitationSerializer(invitation)
            return Response({
                'success': True,
                'message': 'Invitation accepted',
                'invitation': serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            'success': False,
            'error': 'Cannot accept invitation'
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def reject(self, request, pk=None):
        invitation = self.get_object()

        if invitation.invited_user !=request.user:
            return Response({
                'success': False,
                'error': 'Not authorized'
            }, status=status.HTTP_403_FORBIDDEN)
        if invitation.reject():
            serializer = RoomInvitationSerializer(invitation)
            return Response({
                'success': True,
                'message': 'Invitation rejected',
                'invitation': serializer.data
            }, status=status.HTTP_200_OK)
        return Response({
            'success': False,
            'error': 'Cannot reject invitation'
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def invite_users(self, request):
        serializer = RoomInvitationCreateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                room = ChatRoom.objects.get(id=serializer.validated_data['room_id'])
                permission = IsRoomAdmin()
                if not permission.has_object_permission(request, self, room):
                    return Response({
                        'success': False,
                        'error': 'Only admins can invite users'
                    }, status=status.HTTP_403_FORBIDDEN)

                invitations = []
                for user_id in serializer.validated_data['invited_user_ids']:
                    try:
                        user = User.objects.get(id=user_id)
                        if not RoomMember.objects.filter(room=room, member=user).exists():
                            invitation, created = RoomInvitation.objects.get_or_create(
                                room=room,
                                invited_user=user,
                                defaults={
                                    'invited_by': request.user,
                                    'expires_at': timezone.now() + timedelta(days=7)
                                }
                            )
                            if created:
                                invitations.append(RoomInvitationSerializer(invitation).data)
                    except User.DoesNotExist:
                        pass

                return Response({
                    'success': True,
                    'message': f'Invited {len(invitations)} users',
                    'invitations': invitations
                }, status=status.HTTP_200_OK)
            except ChatRoom.DoesNotExist:
                return Response({
                    'success': False,
                    'error': 'Room not found'
                }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class UserStatusViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def online_status(self, request):
        user_ids = request.query_params.getlist('user_ids')
        users = User.objects.filter(id__in=user_ids)
        statuses = []
        for user in users:
            try:
                status_obj = UserStatus.objects.get(user=user)
                statuses.append(UserStatusSerializer(status_obj).data)
            except UserStatus.DoesNotExist:
                pass

        return Response({
            'success': True,
            'statuses': statuses
        }, status=status.HTTP_200_OK)















