import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from asgiref.sync import async_to_sync
from .models import ChatRoom, RoomMember, UserStatus
from apps.messages.models import Message, ReadReceipt
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope["user"]

        is_member = await self.check_room_membership()
        if not is_member:
            await self.close()
            return

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        await self.update_user_status(is_online=True)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_presence',
                'user_id': str(self.user.id),
                'status': 'online',
                'username': self.user.username
            }
        )
        logger.info(f"User {self.user.username} connected to room {self.room_id}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
            )
        await self.update_user_status(is_online=False)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_presence',
                'user_id': str(self.user.id),
                'status':'offline',
                'username': self.user.username
            }
        )
        logger.info(f"User {self.user.username} disconnected from room {self.room_id}")

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')

            if message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'typing':
                await self.handle_typing(data)
            elif message_type == 'message_read':
                await self.handle_message_read(data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    async def handle_chat_message(self, data):
        message_text = data.get('message', '').strip()
        file_url = data.get('file_url')

        if not message_text and file_url:
            return
        message_obj = await self.save_message(message_text, file_url)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
            'type': 'chat_message',
                'message_id': str(message_obj.id),
                'sender_id': str(self.user.id),
                'sender': self.user.username,
                'message': message_text,
                'file_url': file_url,
                'created_at': message_obj.created_at.isoformat(),
                'avatar': self.user.get_avatar_url()
        })
        await self.update_room_last_message()

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'user_id': str(self.user.id),
                'username': self.user.username,
                'is_typing': False
            }
        )

    async def handle_typing(self, data):
        is_typing = data.get('is_typing', False)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'user_id': str(self.user.id),
                'username': self.user.username,
                'is_typing': is_typing
            }
        )

    async def handle_message_read(self, data):
        message_id = data.get('message_id')

        await self.mark_message_as_read(message_id)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'message_read',
                'message_id': message_id,
                'user_id': str(self.user.id),
                'username': self.user.username
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'data':{
                'message_id': event['message_id'],
                'sender_id': event['sender_id'],
                'sender': event['sender'],
                'message': event['message'],
                'file_url': event['file_url'],
                'created_at': event['created_at'],
                'avatar': event['avatar']
            }
        }))

    async def typing_indicator(self, event):
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'typing_indicator',
                'data': {
                    'user_id': event['user_id'],
                    'username': event['username'],
                    'is_typing': event['is_typing']
                }
            }))

    async def message_read(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message_read',
            'data': {
                'message_id': event['message_id'],
                'user_id': event['user_id'],
                'username': event['username']
            }
        }))

    async def user_presence(self, event):
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'user_presence',
                'data': {
                    'user_id': event['user_id'],
                    'username': event['username'],
                    'status': event['status']
                }
            }))

    @database_sync_to_async
    def check_room_membership(self):
        try:
            room = ChatRoom.objects.get(id=self.room_id)
            return RoomMember.objects.filter(
                room=room,
                member=self.user,
                is_active=True
            ).exists()
        except:
            return False

    @database_sync_to_async
    def save_message(self, message_text, file_url):

        room = ChatRoom.objects.get(id=self.room_id)
        message = Message.objects.create(
            room=room,
            sender=self.user,
            content=message_text,
            file_url=file_url
        )
        return message

    @database_sync_to_async
    def mark_message_as_read(self, message_id):


        try:
            message = Message.objects.get(id=message_id)
            ReadReceipt.objects.get_or_create(
                message=message,
                user=self.user
            )
        except:
            pass

    @database_sync_to_async
    def update_user_status(self, is_online):

        status_obj, created = UserStatus.objects.get_or_create(user=self.user)
        status_obj.is_online = is_online
        status_obj.room_id = self.room_id if is_online else None
        status_obj.save()

    @database_sync_to_async
    def update_room_last_message(self):

        room = ChatRoom.objects.get(id=self.room_id)
        room.last_message_at = timezone.now()
        room.save(update_fields=['last_message_at'])





