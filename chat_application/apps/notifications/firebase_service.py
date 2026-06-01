import firebase_admin
from firebase_admin import credentials, messaging
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class FirebaseService:

    def __init__(self):
        self.initialize_firebase()

    @staticmethod
    def initialize_firebase():
        try:
            if not firebase_admin._apps:
                creds_dict = {
                    'type': 'service_account',
                    'project_id': settings.FIREBASE_PROJECT_ID,
                    'private_key_id': settings.FIREBASE_PRIVATE_KEY_ID,
                    'private_key': settings.FIREBASE_PRIVATE_KEY.replace('\\n', '\n'),
                    'client_email': settings.FIREBASE_CLIENT_EMAIL,
                    'client_id': settings.FIREBASE_CLIENT_ID,
                    'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                    'token_uri': 'https://oauth2.googleapis.com/token',
                    'auth_provider_x509_cert_url': 'https://www.googleapis.com/oauth2/v1/certs',
                }

                creds = credentials.Certificate(creds_dict)
                firebase_admin.initialize_app(creds)

                logger.info("Firebase initialized successfully")

        except Exception as e:
            logger.error(f"Firebase initialization error: {e}")

    @staticmethod
    def send_notification(device_token, title, body, data=None):
        try:
            if not device_token:
                return False

            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body
                ),
                data=data or {},
                token=device_token
            )

            response = messaging.send(message)

            logger.info(f"Push notification sent: {response}")
            return True

        except Exception as e:
            logger.error(f"Error sending push notification: {e}")
            return False

    @staticmethod
    def send_multicast(tokens, title, body, data=None):
        try:
            if not tokens:
                return None

            message = messaging.MulticastMessage(
                notification=messaging.Notification(
                    title=title,
                    body=body
                ),
                data=data or {},
                tokens=tokens
            )

            response = messaging.send_multicast(message)

            logger.info(
                f"Sent: {response.success_count}, "
                f"Failed: {response.failure_count}"
            )

            return response

        except Exception as e:
            logger.error(f"Error sending multicast notification: {e}")
            return None

    @staticmethod
    def send_topic_notification(topic, title, body, data=None):
        try:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body
                ),
                data=data or {},
                topic=topic
            )

            response = messaging.send(message)

            logger.info(
                f"Topic notification sent to {topic}: {response}"
            )

            return True

        except Exception as e:
            logger.error(f"Error sending topic notification: {e}")
            return False

    @staticmethod
    def subscribe_to_topic(tokens, topic):
        try:
            response = messaging.subscribe_to_topic(
                tokens,
                topic
            )

            logger.info(
                f"Subscribed {response.success_count} devices to {topic}"
            )

            return True

        except Exception as e:
            logger.error(f"Error subscribing to topic: {e}")
            return False

    @staticmethod
    def unsubscribe_from_topic(tokens, topic):
        try:
            response = messaging.unsubscribe_from_topic(
                tokens,
                topic
            )

            logger.info(
                f"Unsubscribed {response.success_count} devices from {topic}"
            )

            return True

        except Exception as e:
            logger.error(f"Error unsubscribing from topic: {e}")
            return False