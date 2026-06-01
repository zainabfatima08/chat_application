import django_filters
from .models import ChatRoom

class RoomFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains')
    room_type = django_filters.ChoiceFilter(choices=ChatRoom.ROOM_TYPE_CHOICES)
    is_private = django_filters.BooleanFilter()
    is_active = django_filters.BooleanFilter()

    class Meta:
        model = ChatRoom
        fields = ['name', 'room_type', 'is_private', 'is_active']
