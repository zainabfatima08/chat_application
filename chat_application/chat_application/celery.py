import os

from celery import Celery
from celery.schedules import crontab
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'chat_application.settings')

app = Celery('realtime_chat')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks()

app.conf.beat_schedule = {
    'clean-expired-notifications': {
        'task' : 'apps.notifications.tasks.clean_expired_notifications',
        'schedule': crontab(hour=0, minute = 0),
    },
    'update-user-presence' : {
        'task' : 'core.presence_service.update_presence_status',
        'schedule': 300.0,
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')