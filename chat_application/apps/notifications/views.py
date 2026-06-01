from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

from .models import (
    Notification, NotificationLog, NotificationPreference,
    UnreadNotificationCount, NotificationTemplate
)
from .serializers import (
    NotificationListSerializer, NotificationDetailSerializer,
    NotificationCreateSerializer, NotificationPreferenceSerializer,
    UnreadNotificationCountSerializer, NotificationTemplateSerializer,
    BulkNotificationActionSerializer, MarkNotificationAsReadSerializer
)
from .permissions import IsNotificationOwner
from apps.common.pagination import StandardPagination


class NotificationViewSet(viewsets.ModelViewSet):

    queryset = Notification.objects.all()
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action == 'create':
            return NotificationCreateSerializer
        elif self.action == 'retrieve':
            return NotificationDetailSerializer
        return NotificationListSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Notification.objects.filter(user=user).order_by('-created_at')

        notification_type = self.request.query_params.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)

        is_read = self.request.query_params.get('is_read')
        if is_read is not None:
            is_read = is_read.lower() == 'true'
            queryset = queryset.filter(is_read=is_read)

        priority = self.request.query_params.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)

        return queryset

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=False, methods=['get'])
    def unread(self, request):
        unread = self.get_queryset().filter(is_read=False)

        page = self.paginate_queryset(unread)
        if page is not None:
            serializer = NotificationListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = NotificationListSerializer(unread, many=True, context={'request': request})
        return Response({
            'success': True,
            'notifications': serializer.data,
            'count': unread.count()
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

        return Response({
            'success': True,
            'unread_count': unread_count
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()

        if notification.user != request.user:
            return Response({
                'success': False,
                'error': 'Not authorized'
            }, status=status.HTTP_403_FORBIDDEN)

        notification.mark_as_read()
        UnreadNotificationCount.decrement(request.user)

        serializer = NotificationDetailSerializer(notification, context={'request': request})
        return Response({
            'success': True,
            'message': 'Notification marked as read',
            'notification': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def mark_as_unread(self, request, pk=None):
        notification = self.get_object()

        if notification.user != request.user:
            return Response({
                'success': False,
                'error': 'Not authorized'
            }, status=status.HTTP_403_FORBIDDEN)

        notification.mark_as_unread()
        UnreadNotificationCount.increment(request.user)

        serializer = NotificationDetailSerializer(notification, context={'request': request})
        return Response({
            'success': True,
            'message': 'Notification marked as unread',
            'notification': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def mark_all_as_read(self, request):
        notifications = Notification.objects.filter(
            user=request.user,
            is_read=False
        )

        count = notifications.count()
        notifications.update(is_read=True, read_at=timezone.now())

        UnreadNotificationCount.objects.filter(user=request.user).update(count=0)

        return Response({
            'success': True,
            'message': f'Marked {count} notifications as read'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def bulk_action(self, request):
        serializer = BulkNotificationActionSerializer(data=request.data)
        if serializer.is_valid():
            notification_ids = serializer.validated_data['notification_ids']
            action_type = serializer.validated_data['action']

            notifications = Notification.objects.filter(
                id__in=notification_ids,
                user=request.user
            )

            if action_type == 'mark_read':
                count = notifications.filter(is_read=False).count()
                notifications.update(is_read=True, read_at=timezone.now())
                UnreadNotificationCount.objects.filter(user=request.user).update(
                    count=max(0, UnreadNotificationCount.get_count(request.user) - count)
                )
                message = f'Marked {count} notifications as read'

            elif action_type == 'mark_unread':
                count = notifications.filter(is_read=True).count()
                notifications.update(is_read=False, read_at=None)
                UnreadNotificationCount.objects.filter(user=request.user).update(
                    count=UnreadNotificationCount.get_count(request.user) + count
                )
                message = f'Marked {count} notifications as unread'

            elif action_type == 'delete':
                count = notifications.count()
                notifications.delete()
                message = f'Deleted {count} notifications'

            return Response({
                'success': True,
                'message': message
            }, status=status.HTTP_200_OK)

        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['delete'])
    def clear_all(self, request):
        count = Notification.objects.filter(user=request.user).count()
        Notification.objects.filter(user=request.user).delete()

        UnreadNotificationCount.objects.filter(user=request.user).update(count=0)

        return Response({
            'success': True,
            'message': f'Deleted {count} notifications'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['delete'])
    def clear_read(self, request):
        count = Notification.objects.filter(
            user=request.user,
            is_read=True
        ).count()
        Notification.objects.filter(user=request.user, is_read=True).delete()

        return Response({
            'success': True,
            'message': f'Deleted {count} read notifications'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        notification_type = request.query_params.get('type')

        if not notification_type:
            return Response({
                'success': False,
                'error': 'type parameter is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        notifications = self.get_queryset().filter(notification_type=notification_type)

        page = self.paginate_queryset(notifications)
        if page is not None:
            serializer = NotificationListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = NotificationListSerializer(notifications, many=True, context={'request': request})
        return Response({
            'success': True,
            'notifications': serializer.data
        }, status=status.HTTP_200_OK)


class NotificationPreferenceViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get', 'put'])
    def my_preferences(self, request):
        try:
            preference = request.user.notification_preference
        except NotificationPreference.DoesNotExist:
            preference = NotificationPreference.objects.create(user=request.user)

        if request.method == 'PUT':
            serializer = NotificationPreferenceSerializer(
                preference,
                data=request.data,
                partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'success': True,
                    'message': 'Preferences updated',
                    'preferences': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'success': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = NotificationPreferenceSerializer(preference)
        return Response({
            'success': True,
            'preferences': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def enable_all(self, request):
        preference = NotificationPreference.objects.get_or_create(user=request.user)[0]
        preference.notifications_enabled = True
        preference.email_notifications = True
        preference.push_notifications = True
        preference.save()

        serializer = NotificationPreferenceSerializer(preference)
        return Response({
            'success': True,
            'message': 'All notifications enabled',
            'preferences': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def disable_all(self, request):
        preference = NotificationPreference.objects.get_or_create(user=request.user)[0]
        preference.notifications_enabled = False
        preference.save()

        serializer = NotificationPreferenceSerializer(preference)
        return Response({
            'success': True,
            'message': 'All notifications disabled',
            'preferences': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def enable_dnd(self, request):
        duration_hours = request.data.get('duration_hours', 1)

        preference = NotificationPreference.objects.get_or_create(user=request.user)[0]
        preference.do_not_disturb = True
        preference.dnd_start = timezone.now()
        preference.dnd_end = timezone.now() + timedelta(hours=duration_hours)
        preference.save()

        serializer = NotificationPreferenceSerializer(preference)
        return Response({
            'success': True,
            'message': f'Do Not Disturb enabled for {duration_hours} hour(s)',
            'preferences': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def disable_dnd(self, request):
        preference = NotificationPreference.objects.get_or_create(user=request.user)[0]
        preference.do_not_disturb = False
        preference.dnd_start = None
        preference.dnd_end = None
        preference.save()

        serializer = NotificationPreferenceSerializer(preference)
        return Response({
            'success': True,
            'message': 'Do Not Disturb disabled',
            'preferences': serializer.data
        }, status=status.HTTP_200_OK)


class NotificationTemplateViewSet(viewsets.ReadOnlyModelViewSet):

    queryset = NotificationTemplate.objects.filter(is_active=True)
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['post'])
    def render(self, request, pk=None):
        template = self.get_object()
        context = request.data.get('context', {})

        rendered = template.render(context)
        return Response({
            'success': True,
            'rendered': rendered
        }, status=status.HTTP_200_OK)





