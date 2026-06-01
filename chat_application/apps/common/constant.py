from enum import Enum

class RoomType(Enum):
    DIRECT = 'direct'
    GROUP = 'group'
    CHANNEL = 'channel'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]

class MessageType(Enum):
    TEXT = 'text'
    IMAGE = 'image'
    FILE = 'file'
    VIDEO = 'video'
    AUDIO = 'audio'
    LOCATION = 'location'
    SYSTEM = 'system'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]

class NotificationType(Enum):
    MESSAGE = 'message'
    ROOM_INVITE = 'room_invite'
    ROOM_MENTION = 'room_mention'
    FRIEND_REQUEST = 'friend_request'
    MESSAGE_REACTION = 'message_reaction'
    MESSAGE_REPLY = 'message_reply'
    TYPING = 'typing'
    USER_ONLINE = 'user_online'
    SYSTEM = 'system'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]


class PriorityLevel(Enum):
    LOW = 'low'
    NORMAL = 'normal'
    HIGH = 'high'
    URGENT = 'urgent'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]


class UserStatus(Enum):
    ONLINE = 'online'
    OFFLINE = 'offline'
    AWAY = 'away'
    DO_NOT_DISTURB = 'do_not_disturb'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]


class RoleType(Enum):
    ADMIN = 'admin'
    MODERATOR = 'moderator'
    MEMBER = 'member'

    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]


API_RESPONSE_STATUS = {
    'SUCCESS': 'success',
    'ERROR': 'error',
    'PENDING': 'pending',
    'PROCESSING': 'processing'
}


DEFAULTS = {
    'MESSAGES_PER_PAGE': 30,
    'ROOMS_PER_PAGE': 20,
    'USERS_PER_PAGE': 20,
    'NOTIFICATIONS_PER_PAGE': 20,
    'MESSAGE_RETENTION_DAYS': 90,
    'NOTIFICATION_EXPIRY_DAYS': 30,
    'USER_PRESENCE_EXPIRY_SECONDS': 300,
    'MAX_ROOM_NAME_LENGTH': 100,
    'MAX_MESSAGE_LENGTH': 5000,
    'MAX_FILE_SIZE_MB': 5,
}


ERROR_MESSAGES = {
    'AUTHENTICATION_REQUIRED': 'Authentication is required.',
    'PERMISSION_DENIED': 'You do not have permission to perform this action.',
    'RESOURCE_NOT_FOUND': 'Resource not found.',
    'INVALID_DATA': 'Invalid data provided.',
    'SERVER_ERROR': 'An unexpected server error occurred.',
    'RATE_LIMIT': 'Rate limit exceeded. Please try again later.',
    'ROOM_NOT_FOUND': 'Room not found.',
    'MESSAGE_NOT_FOUND': 'Message not found.',
    'USER_NOT_FOUND': 'User not found.',
}


SUCCESS_MESSAGES = {
    'CREATED': 'Resource created successfully.',
    'UPDATED': 'Resource updated successfully.',
    'DELETED': 'Resource deleted successfully.',
    'ACTION_COMPLETED': 'Action completed successfully.',
}



CACHE_KEYS = {
    'USER_PROFILE': 'user_profile:{user_id}',
    'ROOM_MEMBERS': 'room_members:{room_id}',
    'UNREAD_MESSAGES': 'unread_messages:{user_id}',
    'USER_PRESENCE': 'user_presence:{user_id}',
    'ROOM_LAST_MESSAGE': 'room_last_message:{room_id}',
}