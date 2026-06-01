from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import MessageViewSet, ReadReceiptViewSet, MessageReactionViewSet


messages_router = DefaultRouter()
messages_router.register(r'messages', MessageViewSet, basename='message')

urlpatterns = [
    path('rooms/<uuid:room_id>/', include(messages_router.urls)),
]