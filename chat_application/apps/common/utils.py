import uuid
import re
from django.utils.text import slugify
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


def generate_unique_username(first_name='', last_name=''):
    base_username = f"{first_name}{last_name}".lower()
    base_username = re.sub(r'[^a-z0-9]', '', base_username)

    if not base_username:
        base_username = 'user'

    username = base_username
    counter = 1

    while User.objects.filter(username=username).exists():
        username = f"{base_username}{counter}"
        counter += 1

    return username


def generate_unique_slug(name, model):
    base_slug = slugify(name)
    slug = base_slug
    counter = 1

    while model.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_username(username):
    pattern = r'^[a-zA-Z0-9_]{3,30}$'
    return re.match(pattern, username) is not None


def validate_phone(phone):
    pattern = r'^\+?1?\d{9,15}$'
    return re.match(pattern, phone) is not None


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_device_type(request):
    user_agent = request.META.get('HTTP_USER_AGENT', '').lower()

    if 'mobile' in user_agent or 'android' in user_agent:
        return 'mobile'
    elif 'tablet' in user_agent or 'ipad' in user_agent:
        return 'tablet'

    return 'desktop'


def format_datetime(dt, format_string='%Y-%m-%d %H:%M:%S'):
    if isinstance(dt, datetime):
        return dt.strftime(format_string)
    return str(dt)


def time_ago(dt):
    if not dt:
        return 'Never'

    diff = timezone.now() - dt

    if diff.days > 365:
        return f"{diff.days // 365} year{'s' if diff.days // 365 > 1 else ''} ago"
    elif diff.days > 30:
        return f"{diff.days // 30} month{'s' if diff.days // 30 > 1 else ''} ago"
    elif diff.days > 0:
        return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
    elif diff.seconds > 3600:
        return f"{diff.seconds // 3600} hour{'s' if diff.seconds // 3600 > 1 else ''} ago"
    elif diff.seconds > 60:
        return f"{diff.seconds // 60} minute{'s' if diff.seconds // 60 > 1 else ''} ago"
    else:
        return 'Just now'


def truncate_text(text, length=100):
    if len(text) > length:
        return text[:length] + '...'
    return text


def sanitize_html(text):
    import html
    return html.escape(text)


def get_pagination_params(request, default_page_size=20, max_page_size=100):
    try:
        page = int(request.query_params.get('page', 1))
        page = max(1, page)
    except (ValueError, TypeError):
        page = 1

    try:
        page_size = int(request.query_params.get('page_size', default_page_size))
        page_size = min(max(1, page_size), max_page_size)
    except (ValueError, TypeError):
        page_size = default_page_size

    return page, page_size


def calculate_offset(page, page_size):
    return (page - 1) * page_size


def get_file_size_display(size_bytes):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024

    return f"{size_bytes:.2f} PB"


def generate_temp_filename(original_filename=''):
    ext = ''
    if original_filename and '.' in original_filename:
        ext = '.' + original_filename.split('.')[-1]

    return f"temp_{uuid.uuid4().hex[:8]}{ext}"


def is_valid_uuid(value):
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


def merge_dicts(*dicts):
    result = {}
    for d in dicts:
        result.update(d)
    return result


def chunk_list(lst, chunk_size):
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i + chunk_size]