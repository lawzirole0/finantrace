from django.db.models import Q

from .models import Conversation, Message


def chat_unread_count(request):
    if request.user.is_authenticated:
        conv_ids = list(
            Conversation.objects.filter(
                Q(user1=request.user) | Q(user2=request.user)
            ).values_list('id', flat=True)
        )
        count = Message.objects.filter(
            conversation_id__in=conv_ids, is_read=False
        ).exclude(sender=request.user).count()
        return {'chat_unread': count}
    return {'chat_unread': 0}
