from django.contrib import admin
from .models import (
    Notification, NotificationLog, NotificationPreference,
    UnreadNotificationCount, NotificationTemplate
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'priority', 'created_at']
    list_filter = ['notification_type', 'is_read', 'priority', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    readonly_fields = ['id', 'created_at', 'updated_at', 'read_at']

    fieldsets = (
        ('Basic Info', {'fields': ('id', 'user', 'notification_type', 'title', 'message')}),
        ('Status', {'fields': ('is_read', 'read_at', 'priority')}),
        ('Related', {'fields': ('related_user', 'related_room', 'related_message')}),
        ('Data', {'fields': ('data', 'action_url')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):

    list_display = ['notification', 'channel', 'status', 'created_at']
    list_filter = ['channel', 'status', 'created_at']
    search_fields = ['notification__id', 'recipient_email']
    readonly_fields = ['id', 'created_at', 'sent_at', 'delivered_at']


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):

    list_display = ['user', 'notifications_enabled', 'email_notifications', 'push_notifications']
    list_filter = ['notifications_enabled', 'email_notifications', 'push_notifications']
    search_fields = ['user__username']


@admin.register(UnreadNotificationCount)
class UnreadNotificationCountAdmin(admin.ModelAdmin):

    list_display = ['user', 'count', 'updated_at']
    list_filter = ['updated_at']
    search_fields = ['user__username']


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):

    list_display = ['name', 'notification_type', 'is_active', 'created_at']
    list_filter = ['notification_type', 'is_active', 'created_at']
    search_fields = ['name', 'title']
