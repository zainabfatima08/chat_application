import django_filters
from .models import Message


class MessageFilter(django_filters.FilterSet):

    message_type = django_filters.ChoiceFilter(choices=Message.MESSAGE_TYPE_CHOICES)
    sender = django_filters.CharFilter(field_name='sender__username', lookup_expr='icontains')
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    has_attachments = django_filters.BooleanFilter(
        method='filter_has_attachments'
    )

    class Meta:
        model = Message
        fields = ['message_type', 'sender', 'created_after', 'created_before']

    def filter_has_attachments(self, queryset, name, value):
        if value:
            return queryset.filter(attachments__isnull=False).distinct()
        return queryset