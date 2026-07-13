from .models import Message, Conversation
from django.db.models import Q


def unread_messages_count(request):
    """Add unread message count to all templates"""
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            unread_count = Message.objects.filter(
                recipient=profile,
                is_read=False
            ).count()
            return {'unread_messages_count': unread_count}
        except Exception:
            return {'unread_messages_count': 0}
    return {'unread_messages_count': 0}
