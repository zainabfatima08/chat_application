from django.apps import AppConfig


class MessagesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.messages'
    verbose_name = 'Chat Messages'
    label = 'chat_messages'

    def ready(self):
        import apps.messages.signals
