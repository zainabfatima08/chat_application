from functools import wraps
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)


def require_login(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response(
                {'success': False, 'error': 'Authentication required'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return view_func(request, *args, **kwargs)

    return wrapper


def require_admin(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            return Response(
                {'success': False, 'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        return view_func(request, *args, **kwargs)

    return wrapper


def rate_limit(calls_per_minute=60):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return view_func(request, *args, **kwargs)

            cache_key = f'rate_limit:{request.user.id}:{view_func.__name__}'
            request_count = cache.get(cache_key, 0)

            if request_count >= calls_per_minute:
                return Response(
                    {'success': False, 'error': 'Rate limit exceeded'},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )

            cache.set(cache_key, request_count + 1, 60)
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def log_action(action_name):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            logger.info(
                f"Action: {action_name} | User: {request.user} | "
                f"Method: {request.method} | Path: {request.path}"
            )
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def cache_result(timeout=300):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            cache_key = f"{view_func.__name__}:{request.user.id}:{request.path}"
            result = cache.get(cache_key)

            if result:
                return result

            result = view_func(request, *args, **kwargs)
            cache.set(cache_key, result, timeout)
            return result

        return wrapper

    return decorator


def validate_request_data(*required_fields):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            missing_fields = []
            for field in required_fields:
                if field not in request.data:
                    missing_fields.append(field)

            if missing_fields:
                return Response(
                    {
                        'success': False,
                        'error': f'Missing required fields: {", ".join(missing_fields)}'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def handle_exceptions(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except Exception as e:
            logger.error(f"Exception in {view_func.__name__}: {str(e)}")
            return Response(
                {'success': False, 'error': 'An error occurred'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    return wrapper