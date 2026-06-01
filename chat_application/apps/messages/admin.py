from django.contrib import admin
from .models import (
    Message, ReadReceipt, MessageAttachment, MessageReaction,
    MessagePin, MessageReport, MessageSearch
)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):

    list_display = ['id', 'sender', 'room', 'message_type', 'is_deleted', 'created_at']
    list_filter = ['message_type', 'is_deleted', 'is_edited', 'created_at']
    search_fields = ['sender__username', 'content', 'room__name']
    readonly_fields = ['id', 'created_at', 'updated_at']

    fieldsets = (
        ('Basic Info', {'fields': ('id', 'room', 'sender', 'content')}),
        ('Type & Files', {'fields': ('message_type', 'file', 'image', 'video', 'audio')}),
        ('Status', {'fields': ('is_edited', 'edited_at', 'is_deleted', 'deleted_at', 'deleted_by')}),
        ('Metadata', {'fields': ('reaction_count', 'read_count', 'reply_to')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(ReadReceipt)
class ReadReceiptAdmin(admin.ModelAdmin):

    list_display = ['user', 'message', 'read_at']
    list_filter = ['read_at']
    search_fields = ['user__username', 'message__id']


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):

    list_display = ['file_name', 'file_type', 'attachment_type', 'uploaded_at']
    list_filter = ['attachment_type', 'uploaded_at']
    search_fields = ['file_name', 'message__id']


@admin.register(MessageReaction)
class MessageReactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'reaction', 'message', 'created_at']
    list_filter = ['reaction', 'created_at']
    search_fields = ['user__username', 'message__id']


@admin.register(MessagePin)
class MessagePinAdmin(admin.ModelAdmin):

    list_display = ['message', 'room', 'pinned_by', 'pinned_at']
    list_filter = ['pinned_at']
    search_fields = ['room__name', 'message__id']


@admin.register(MessageReport)
class MessageReportAdmin(admin.ModelAdmin):

    list_display = ['message', 'reported_by', 'reason', 'status', 'reported_at']
    list_filter = ['reason', 'status', 'reported_at']
    search_fields = ['reported_by__username', 'message__id']


@admin.register(MessageSearch)
class MessageSearchAdmin(admin.ModelAdmin):

    list_display = ['message', 'sender', 'room', 'created_at']
    list_filter = ['created_at']
    search_fields = ['sender__username', 'room__name', 'search_text']
