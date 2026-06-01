from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ChatRoomViewSet, RoomInvitationViewSet, UserStatusViewSet

router = DefaultRouter()
router.register(r'rooms', ChatRoomViewSet, basename='room')
router.register(r'invitations', RoomInvitationViewSet, basename='invitation')
router.register(r'status', UserStatusViewSet, basename='status')

urlpatterns = [
    path('', include(router.urls)),
]