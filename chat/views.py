from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from delivery.throttle import throttle

from .models import Conversation, Message


@login_required
def chat_list(request):
    convs = list(
        Conversation.objects.filter(
            Q(user1=request.user) | Q(user2=request.user)
        ).select_related('user1', 'user2')
    )
    convs.sort(key=lambda c: c.updated_at, reverse=True)
    if not convs:
        return render(request, 'chat/list.html', {'rows': []})

    conv_ids = [c.id for c in convs]
    last_ids = (
        Message.objects.filter(conversation_id__in=conv_ids)
        .values('conversation_id')
        .annotate(mid=Max('id'))
        .values_list('mid', flat=True)
    )
    last_by_conv = {
        m.conversation_id: m
        for m in Message.objects.filter(id__in=last_ids).select_related('sender')
    }

    unread_counts = dict(
        Message.objects.filter(conversation_id__in=conv_ids, is_read=False)
        .exclude(sender=request.user)
        .values('conversation_id')
        .annotate(cnt=Count('id'))
        .values_list('conversation_id', 'cnt')
    )

    rows = []
    for c in convs:
        rows.append({
            'conversation': c,
            'other': c.other_user(request.user),
            'last': last_by_conv.get(c.id),
            'unread': unread_counts.get(c.id, 0),
        })
    return render(request, 'chat/list.html', {'rows': rows})


@login_required
def chat_poll(request, user_id):
    if throttle(f'chat_poll:{request.user.id}', limit=120, period=60):
        return JsonResponse({'error': 'rate-limited'}, status=429)
    other = get_object_or_404(User, id=user_id)
    conv = Conversation.objects.filter(
        Q(user1=request.user, user2=other) | Q(user1=other, user2=request.user)
    ).first()
    msgs = []
    last_id = request.GET.get('after')
    if last_id:
        try:
            last_id = int(last_id)
        except (TypeError, ValueError):
            last_id = None
    if conv is not None:
        qs = conv.messages.select_related('sender')
        if last_id is not None:
            qs = qs.filter(id__gt=last_id)
        msgs = [
            {
                'id': m.id,
                'body': m.body,
                'mine': m.sender_id == request.user.id,
                'time': m.created_at.strftime('%b %d, %I:%M %p'),
            }
            for m in qs.order_by('id')
        ]
        conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    conv_ids = Conversation.objects.filter(
        Q(user1=request.user) | Q(user2=request.user)
    ).values_list('id', flat=True)
    unread = Message.objects.filter(
        conversation_id__in=conv_ids, is_read=False
    ).exclude(sender=request.user).count()

    return JsonResponse({'messages': msgs, 'unread': unread})


@login_required
def chat_room(request, user_id):
    other = get_object_or_404(User, id=user_id)
    if other == request.user:
        messages.error(request, 'You cannot message yourself.')
        return redirect('chat_list')
    conv = Conversation.get_or_create_for(request.user, other)

    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        if not body:
            messages.error(request, 'Message cannot be empty.')
        elif len(body) > 2000:
            messages.error(request, 'Messages are limited to 2000 characters.')
        else:
            Message.objects.create(conversation=conv, sender=request.user, body=body)
            conv.save(update_fields=['updated_at'])
        return redirect('chat_room', user_id=other.id)

    conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    messages_qs = conv.messages.select_related('sender').order_by('-id')
    paginator = Paginator(messages_qs, 50)
    page_number = request.GET.get('page')
    if page_number is None:
        page_number = paginator.num_pages
    page_obj = paginator.get_page(page_number)

    return render(request, 'chat/room.html', {
        'conv': conv,
        'other': other,
        'room_messages': list(reversed(page_obj.object_list)),
        'page_obj': page_obj,
    })
