from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimestampedModel
from django.utils import timezone
import uuid

User = get_user_model()

class ChatRoom(TimestampedModel):
    ROOM_TYPE_CHOICES = [
        ('direct', 'Direct Message'),
        ('group', 'Group Chat'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, blank=True, null=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES, default='direct')
    description = models.TextField(blank=True, null=True, max_length=500)

    # Creator
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_rooms')

    # Room info
    avatar = models.ImageField(upload_to='room_avatars/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_private = models.BooleanField(default=True)

    allow_member_add = models.BooleanField(default=True, help_text="Can members add other users?")
    allow_member_remove = models.BooleanField(default=True, help_text="Can members remove other users?")

    last_message_at = models.DateTimeField(blank=True, null=True)
    member_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'chat_chat_room'
        verbose_name = _('Chat Room')
        verbose_name_plural = _('Chat Rooms')
        ordering = ['-last_message_at']
        indexes = [
            models.Index(fields=['room_type', 'is_active']),
            models.Index(fields=['creator']),
            models.Index(fields=['last_message_at']),
        ]

    def __str(self):
        if self.name:
            return self.name
        return f"Room #{self.id}"

    def get_room_name(self):
        if self.name:
            return self.name
        if self.room_type == 'direct':
            members = self.members.exclude(id=self.creator.id)
            if members.exists():
                return members.first().get_full_name()
            return f"Room #{self.id}"

    def get_other_user(self, current_user):
        if self.room_type == 'direct':
            other = self.members.exclude(id=current_user.id).first()
            return other
        return None

    def add_member(self, user):
        member, created = RoomMember.objects.get_or_create(
            room = self,
            member = user,
        )
        if created:
            self.member_count = self.member_count()
            self.save(update_fields=['member_count'])
        return member, created

    def remove_member(self, user):
        RoomMember.objects.filter(room=self, member=user).delete()
        self.member_count = self.members.count()
        self.save(update_fields=['member_count'])

    @classmethod
    def get_or_create_direct_room(cls, user1, user2):
        users = sorted([user1, user2], key=lambda u: u.id)

        room = cls.objects.filter(
            room_type = 'direct',
            members = users[0]
        ).filter(
            members=users[1]
        ).first()

        if room:
            return room, False

        room = cls.objects.create(
            room_type = 'direct',
            creator = user1,
            is_private = True
        )

        room.members.set(users)
        room.member_count = 2
        room.save(update_fields=['member_count'])

        return room, True


class RoomMember(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('moderator', 'Moderator'),
        ('member', 'Member'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='room_members')
    member = models.ForeignKey(User, on_delete=models.CASCADE, related_name='room_memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')

    is_active = models.BooleanField(default=True)
    is_muted = models.BooleanField(default=False)

    last_read_message_id = models.UUIDField(blank=True, null=True)

    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'chat_room_member'
        verbose_name = _('Room Member')
        verbose_name_plural = _('Room Members')
        unique_together = ('room', 'member')

    def __str__(self):
        return f"{self.member.username} in {self.room}"

    def is_admin(self):
        return self.role == 'admin'

    def is_moderator(self):
        return self.role in ['admin', 'moderator']

    def set_last_read_message(self, message):
        self.last_read_message_id = message.id
        self.save(update_fields=['last_read_message_id'])


class RoomInvitation(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='invitations')
    invited_by = models.ForeignKey(User,on_delete=models.CASCADE,related_name='sent_invitations')
    invited_user = models.ForeignKey(User,on_delete=models.CASCADE,related_name='received_invitations')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    invited_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'chat_room_invitation'
        verbose_name = _('Room Invitation')
        verbose_name_plural = _('Room Invitations')
        unique_together = ('room', 'invited_user')
        indexes = [
            models.Index(fields=['invited_user', 'status']),
            models.Index(fields=['room', 'status']),
        ]

    def __str__(self):
        return f"Invitation to {self.invited_user.username} for {self.room}"

    def is_expired(self):
        return timezone.now() > self.expires_at

    def accept(self):
        if self.status == 'pending' and not self.is_expired():
            self.room.add_member(self.invited_user)
            self.status = 'accepted'
            self.responded_at = timezone.now()
            self.save()
            return True
        return False

    def reject(self):
        if self.status == 'pending':
            self.status = 'rejected'
            self.responded_at = timezone.now()
            self.save()
            return True
        return False


class RoomMessage(models.Model):

    class Meta:
        db_table = 'chat_room_message'
        verbose_name = _('Room Message')
        verbose_name_plural = _('Room Messages')

def get_members(self):
    return User.objects.filter(room_memberships__room=self, room_memberships__is_active=True)


ChatRoom.members = property(get_members)


class RoomBlockedUser(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='blocked_users')
    blocked_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_in_rooms')
    blocked_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='blocking_users'
    )

    reason = models.TextField(blank=True, null=True)
    blocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_room_blocked_user'
        verbose_name = _('Blocked User')
        verbose_name_plural = _('Blocked Users')
        unique_together = ('room', 'blocked_user')

    def __str__(self):
        return f"{self.blocked_user.username} blocked in {self.room}"


class UserStatus(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='chat_status')
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, blank=True, null=True)

    is_online = models.BooleanField(default=False)
    is_typing = models.BooleanField(default=False)

    last_activity = models.DateTimeField(auto_now=True)
    typing_started_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'chat_user_status'
        verbose_name = _('User Status')
        verbose_name_plural = _('User Statuses')

    def __str__(self):
        return f"Status of {self.user.username}"






