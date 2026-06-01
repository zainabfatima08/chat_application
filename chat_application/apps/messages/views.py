from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from django.utils import timezone
from .models import (
    Message, ReadReceipt, MessageAttachment, MessageReaction,
    MessagePin, MessageReport, MessageSearch
)
from .serializers import (
    MessageListSerializer, MessageDetailSerializer, MessageCreateSerializer,
    MessageUpdateSerializer, ReadReceiptSerializer, MessageReactionSerializer,
    MessagePinSerializer, MessageReportSerializer, MessageReportCreateSerializer,
    BulkMessageDeleteSerializer
)
from .permissions import IsMessageOwnerOrAdmin, CanReadMessage
from .filters import MessageFilter
from apps.chat.models import ChatRoom, RoomMember
from apps.common.pagination import StandardPagination
from django.contrib.auth import get_user_model

User = get_user_model()


class MessageViewSet(viewsets.ModelViewSet):

    queryset = Message.objects.filter(is_deleted=False)
    permission_classes = [IsAuthenticated, CanReadMessage]
    filterset_class = MessageFilter
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action == 'create':
            return MessageCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return MessageUpdateSerializer
        elif self.action == 'retrieve':
            return MessageDetailSerializer
        return MessageListSerializer

    def get_queryset(self):
        room_id = self.kwargs.get('room_id')
        if room_id:
            return Message.objects.filter(
                room_id=room_id,
                is_deleted=False
            ).select_related('sender').order_by('-created_at')
        return Message.objects.none()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['room_id'] = self.kwargs.get('room_id')
        return context

    def perform_create(self, serializer):
        message = serializer.save()

        room = message.room
        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None, room_id=None):
        message = self.get_object()

        read_receipt, created = ReadReceipt.objects.get_or_create(
            message=message,
            user=request.user
        )

        message.update_read_count()

        serializer = ReadReceiptSerializer(read_receipt)
        return Response({
            'success': True,
            'message': 'Message marked as read',
            'read_receipt': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def add_reaction(self, request, pk=None, room_id=None):
        message = self.get_object()
        reaction_emoji = request.data.get('reaction')

        if not reaction_emoji:
            return Response({
                'success': False,
                'error': 'Reaction emoji is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        reaction, created = MessageReaction.objects.get_or_create(
            message=message,
            user=request.user,
            defaults={'reaction': reaction_emoji}
        )

        message.reaction_count = message.reactions.count()
        message.save(update_fields=['reaction_count'])

        serializer = MessageReactionSerializer(reaction)
        return Response({
            'success': True,
            'message': 'Reaction added',
            'reaction': serializer.data
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['delete'])
    def remove_reaction(self, request, pk=None, room_id=None):
        message = self.get_object()
        reaction_emoji = request.data.get('reaction')

        try:
            reaction = MessageReaction.objects.get(
                message=message,
                user=request.user,
                reaction=reaction_emoji
            )
            reaction.delete()

            message.reaction_count = message.reactions.count()
            message.save(update_fields=['reaction_count'])

            return Response({
                'success': True,
                'message': 'Reaction removed'
            }, status=status.HTTP_200_OK)
        except MessageReaction.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Reaction not found'
            }, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None, room_id=None):
        message = self.get_object()
        room = message.room

        member = RoomMember.objects.filter(
            room=room,
            member=request.user,
            role='admin'
        ).exists()

        if not member:
            return Response({
                'success': False,
                'error': 'Only admins can pin messages'
            }, status=status.HTTP_403_FORBIDDEN)

        pin, created = MessagePin.objects.get_or_create(
            message=message,
            room=room,
            defaults={'pinned_by': request.user}
        )

        serializer = MessagePinSerializer(pin)
        return Response({
            'success': True,
            'message': 'Message pinned',
            'pin': serializer.data
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def unpin(self, request, pk=None, room_id=None):
        message = self.get_object()
        room = message.room

        member = RoomMember.objects.filter(
            room=room,
            member=request.user,
            role='admin'
        ).exists()

        if not member:
            return Response({
                'success': False,
                'error': 'Only admins can unpin messages'
            }, status=status.HTTP_403_FORBIDDEN)

        MessagePin.objects.filter(message=message, room=room).delete()

        return Response({
            'success': True,
            'message': 'Message unpinned'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def pinned(self, request, room_id=None):
        room = ChatRoom.objects.get(id=room_id)
        pinned_messages = MessagePin.objects.filter(room=room).values_list('message_id', flat=True)
        messages = Message.objects.filter(id__in=pinned_messages).order_by('-created_at')

        serializer = MessageListSerializer(messages, many=True, context={'request': request})
        return Response({
            'success': True,
            'pinned_messages': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def search(self, request, room_id=None):
        query = request.query_params.get('q', '')

        if len(query) < 2:
            return Response({
                'success': False,
                'error': 'Query must be at least 2 characters'
            }, status=status.HTTP_400_BAD_REQUEST)

        messages = Message.objects.filter(
            room_id=room_id,
            is_deleted=False
        ).filter(
            Q(content__icontains=query) |
            Q(file_name__icontains=query)
        ).order_by('-created_at')[:50]

        serializer = MessageListSerializer(messages, many=True, context={'request': request})
        return Response({
            'success': True,
            'messages': serializer.data,
            'count': len(messages)
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def report(self, request, pk=None, room_id=None):
        message = self.get_object()
        serializer = MessageReportCreateSerializer(data=request.data)

        if serializer.is_valid():
            report, created = MessageReport.objects.get_or_create(
                message=message,
                reported_by=request.user,
                defaults={
                    'reason': serializer.validated_data['reason'],
                    'description': serializer.validated_data.get('description', '')
                }
            )

            report_serializer = MessageReportSerializer(report)
            return Response({
                'success': True,
                'message': 'Message reported',
                'report': report_serializer.data
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def bulk_delete(self, request, room_id=None):
        serializer = BulkMessageDeleteSerializer(data=request.data)
        if serializer.is_valid():
            messages = Message.objects.filter(
                id__in=serializer.validated_data['message_ids'],
                sender=request.user
            )

            count = 0
            for message in messages:
                message.soft_delete(request.user)
                count += 1

            return Response({
                'success': True,
                'message': f'Deleted {count} messages'
            }, status=status.HTTP_200_OK)

        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def unread_count(self, request, room_id=None):
        unread = Message.objects.filter(
            room_id=room_id,
            is_deleted=False
        ).exclude(
            read_receipts__user=request.user
        ).exclude(
            sender=request.user
        ).count()

        return Response({
            'success': True,
            'unread_count': unread
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def mark_all_as_read(self, request, pk=None, room_id=None):
        messages = Message.objects.filter(
            room_id=room_id,
            is_deleted=False
        ).exclude(read_receipts__user=request.user)

        count = 0
        for message in messages:
            ReadReceipt.objects.get_or_create(
                message=message,
                user=request.user
            )
            message.update_read_count()
            count += 1

        return Response({
            'success': True,
            'message': f'Marked {count} messages as read'
        }, status=status.HTTP_200_OK)


class ReadReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ReadReceipt.objects.all()
    serializer_class = ReadReceiptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        message_id = self.kwargs.get('message_id')
        if message_id:
            return ReadReceipt.objects.filter(message_id=message_id)
        return ReadReceipt.objects.none()


class MessageReactionViewSet(viewsets.ReadOnlyModelViewSet):

    queryset = MessageReaction.objects.all()
    serializer_class = MessageReactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        message_id = self.kwargs.get('message_id')
        if message_id:
            return MessageReaction.objects.filter(message_id=message_id)
        return MessageReaction.objects.none()



