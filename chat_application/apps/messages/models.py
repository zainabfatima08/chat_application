from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimestampedModel
from apps.chat.models import ChatRoom
from django.utils import timezone

import uuid

User = get_user_model()

class Message(TimestampedModel):
    MESSAGE_TYPE_CHOICES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('file', 'File'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('location', 'Location'),
        ('system', 'System'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')

    content = models.TextField(blank=True, null=True)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES, default='text')

    file = models.FileField(upload_to='chat_files/', blank=True, null=True)
    file_name = models.CharField(max_length=255, blank=True, null=True)
    file_size = models.BigIntegerField(blank=True, null=True)  # in bytes
    file_type = models.CharField(max_length=50, blank=True, null=True)  # MIME type

    image = models.ImageField(upload_to='chat_images/', blank=True, null=True)
    thumbnail = models.ImageField(upload_to='chat_thumbnails/', blank=True, null=True)
    image_width = models.IntegerField(blank=True, null=True)
    image_height = models.IntegerField(blank=True, null=True)


    video = models.FileField(upload_to='chat_videos/', blank=True, null=True)
    video_duration = models.IntegerField(blank=True, null=True)  # in seconds

    audio = models.FileField(upload_to='chat_audio/', blank=True, null=True)
    audio_duration = models.IntegerField(blank=True, null=True)  # in seconds

    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    location_name = models.CharField(max_length=255, blank=True, null=True)

    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(blank=True, null=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(blank=True, null=True)
    deleted_by = models.ForeignKey(User,on_delete=models.SET_NULL,blank=True,null=True,related_name='deleted_messages')

    reply_to = models.ForeignKey('self',on_delete=models.SET_NULL,blank=True,null=True,related_name='replies')

    reaction_count = models.IntegerField(default=0)

    read_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'messages_message'
        verbose_name = _('Message')
        verbose_name_plural = _('Messages')
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['room', 'created_at']),
            models.Index(fields=['sender']),
            models.Index(fields=['is_deleted']),
            models.Index(fields=['room', 'is_deleted']),
        ]

    def __str__(self):
        return f"Message from {self.sender.username} in {self.room}"

    def get_display_content(self):
        if self.is_deleted:
            return "This message was deleted"
        return self.content

    def mark_as_edited(self):
        self.is_edited = True
        self.edited_at = timezone.now()
        self.save(update_fields=['is_edited', 'edited_at'])

    def soft_delete(self, deleted_by):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = deleted_by
        self.save(update_fields=['is_deleted', 'deleted_at', 'deleted_by'])

    def update_read_count(self):
        self.read_count = self.read_receipts.count()
        self.save(update_fields=['read_count'])


class ReadReceipt(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='read_receipts')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reads')

    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages_read_receipt'
        verbose_name = _('Read Receipt')
        verbose_name_plural = _('Read Receipts')
        unique_together = ('message', 'user')
        indexes = [
            models.Index(fields=['message', 'user']),
            models.Index(fields=['user', 'read_at']),
        ]

    def __str__(self):
        return f"{self.user.username} read {self.message.id}"


class MessageAttachment(models.Model):

    ATTACHMENT_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('document', 'Document'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='attachments')

    # File info
    file = models.FileField(upload_to='message_attachments/')
    file_name = models.CharField(max_length=255)
    file_size = models.BigIntegerField()  # in bytes
    file_type = models.CharField(max_length=50)  # MIME type

    # Type
    attachment_type = models.CharField(max_length=20, choices=ATTACHMENT_TYPE_CHOICES)

    # Metadata
    width = models.IntegerField(blank=True, null=True)  # for images/videos
    height = models.IntegerField(blank=True, null=True)
    duration = models.IntegerField(blank=True, null=True)  # for videos/audio (in seconds)

    # Timestamps
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages_message_attachment'
        verbose_name = _('Message Attachment')
        verbose_name_plural = _('Message Attachments')
        ordering = ['uploaded_at']

    def __str__(self):
        return f"Attachment: {self.file_name}"

    def get_file_size_mb(self):
        """Get file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)


class MessageReaction(models.Model):

    REACTION_CHOICES = [
        ('👍', 'Thumbs Up'),
        ('❤️', 'Heart'),
        ('😂', 'Laughing'),
        ('😮', 'Surprised'),
        ('😢', 'Sad'),
        ('😡', 'Angry'),
        ('👏', 'Clapping'),
        ('🔥', 'Fire'),
        ('✨', 'Sparkles'),
        ('🎉', 'Party'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reactions')

    reaction = models.CharField(max_length=10, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages_message_reaction'
        verbose_name = _('Message Reaction')
        verbose_name_plural = _('Message Reactions')
        unique_together = ('message', 'user', 'reaction')
        indexes = [
            models.Index(fields=['message', 'reaction']),
        ]

    def __str__(self):
        return f"{self.user.username} reacted {self.reaction} to message {self.message.id}"


class MessageSearch(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.OneToOneField(Message, on_delete=models.CASCADE, related_name='search_index')
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE)
    sender = models.ForeignKey(User, on_delete=models.CASCADE)

    # Search fields
    search_text = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages_message_search'
        verbose_name = _('Message Search')
        verbose_name_plural = _('Message Searches')
        indexes = [
            models.Index(fields=['room', 'created_at']),
        ]

    def __str__(self):
        return f"Search index for message {self.message.id}"


class MessagePin(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='pins')
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='pinned_messages')
    pinned_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pinned_messages')

    pinned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages_message_pin'
        verbose_name = _('Message Pin')
        verbose_name_plural = _('Message Pins')
        unique_together = ('message', 'room')

    def __str__(self):
        return f"Pinned message {self.message.id} in {self.room}"


class MessageReport(models.Model):

    REPORT_REASON_CHOICES = [
        ('spam', 'Spam'),
        ('abuse', 'Abusive Content'),
        ('harassment', 'Harassment'),
        ('inappropriate', 'Inappropriate Content'),
        ('copyright', 'Copyright Violation'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('resolved', 'Resolved'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='reports')
    reported_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reports')

    reason = models.CharField(max_length=50, choices=REPORT_REASON_CHOICES)
    description = models.TextField(blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Admin review
    reviewed_by = models.ForeignKey(User,on_delete=models.SET_NULL,blank=True,null=True,related_name='reviewed_reports')
    review_notes = models.TextField(blank=True, null=True)

    # Timestamps
    reported_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'messages_message_report'
        verbose_name = _('Message Report')
        verbose_name_plural = _('Message Reports')
        ordering = ['-reported_at']
        indexes = [
            models.Index(fields=['message']),
            models.Index(fields=['reported_by']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Report for message {self.message.id}"








