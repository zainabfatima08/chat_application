from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response


class CustomAPIException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'An error occurred.'
    default_code = 'error'


class RoomNotFoundException(CustomAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'Room not found.'
    default_code = 'room_not_found'


class MessageNotFoundException(CustomAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'Message not found.'
    default_code = 'message_not_found'


class UnauthorizedException(CustomAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = 'You do not have permission to access this resource.'
    default_code = 'unauthorized'


class UserNotFoundException(CustomAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'User not found.'
    default_code = 'user_not_found'


class InvalidRequestException(CustomAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Invalid request.'
    default_code = 'invalid_request'


class RateLimitException(CustomAPIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = 'Rate limit exceeded. Please try again later.'
    default_code = 'rate_limit_exceeded'


class ValidationException(CustomAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Validation error.'
    default_code = 'validation_error'


def custom_exception_handler(exc, context):
    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            'success': False,
            'error': response.data.get('detail', 'An error occurred'),
            'status_code': response.status_code
        }
    else:
        response = Response(
            {
                'success': False,
                'error': 'An unexpected error occurred',
                'status_code': status.HTTP_500_INTERNAL_SERVER_ERROR
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    return response