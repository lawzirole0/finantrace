from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from payments.decorators import subscription_required
from .models import PlatformConnection, MessageTemplate, InboxMessage
from .services import sync_platform

PLATFORM_INFO = {
    'whatsapp': {'icon': 'chat', 'color': '#25D366', 'bg': '#e6f9ee'},
    'email': {'icon': 'mail', 'color': '#ea4335', 'bg': '#fce8e6'},
    'facebook': {'icon': 'groups', 'color': '#1877f2', 'bg': '#e7f0fe'},
    'instagram': {'icon': 'photo_camera', 'color': '#e4405f', 'bg': '#fde8ed'},
    'x': {'icon': 'tag', 'color': '#000000', 'bg': '#ececec'},
    'tiktok': {'icon': 'music_note', 'color': '#010101', 'bg': '#e6e6e6'},
    'youtube': {'icon': 'play_circle', 'color': '#ff0000', 'bg': '#fee9e9'},
    'telegram': {'icon': 'send', 'color': '#0088cc', 'bg': '#e6f4fb'},
    'pinterest': {'icon': 'image', 'color': '#e60023', 'bg': '#fde8ec'},
    'snapchat': {'icon': 'flash_on', 'color': '#e6e600', 'bg': '#fffde0'},
    'linkedin': {'icon': 'work', 'color': '#0a66c2', 'bg': '#e6f0fa'},
    'stripe': {'icon': 'credit_card', 'color': '#635bff', 'bg': '#f0eeff'},
    'paypal': {'icon': 'payments', 'color': '#003087', 'bg': '#e6edf6'},
    'shopify': {'icon': 'store', 'color': '#5e8e3e', 'bg': '#edf5e9'},
    'etsy': {'icon': 'handcraft', 'color': '#d5641c', 'bg': '#fcedf0'},
    'square': {'icon': 'apps', 'color': '#007bff', 'bg': '#e6f2ff'},
}



@login_required
def connections_view(request):
    connections = PlatformConnection.objects.filter(user=request.user).select_related('user')
    templates = MessageTemplate.objects.filter(user=request.user)
    inbox_unread_count = InboxMessage.objects.filter(user=request.user, status='unread').count()

    conn_metrics = {}
    for c in connections:
        meta = c.get_metadata_dict()
        conn_metrics[c.id] = meta.get("synced_metrics", {})

    return render(request, 'connections/index.html', {
        'connections': connections,
        'conn_metrics': conn_metrics,
        'templates': templates,
        'platform_info': PLATFORM_INFO,
        'inbox_unread_count': inbox_unread_count,
    })


@login_required
def connect_platform_view(request):
    if request.method == 'POST':
        platform = request.POST.get('platform')
        label = request.POST.get('label', '')
        account_name = request.POST.get('account_name', '')
        account_email = request.POST.get('account_email', '')

        if not platform or platform not in dict(PlatformConnection.PLATFORM_CHOICES):
            messages.error(request, 'Please select a valid platform.')
            return redirect('connect_platform')

        if PlatformConnection.objects.filter(user=request.user, platform=platform, account_id=account_email or account_name).exists():
            messages.warning(request, f'This {dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform)} account is already connected.')
            return redirect('connections')

        PlatformConnection.objects.create(
            user=request.user,
            platform=platform,
            label=label or f"My {dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform)}",
            account_id=account_email or account_name,
            account_name=account_name,
            account_email=account_email,
            is_active=True,
        )
        messages.success(request, f'{dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform)} connected successfully!')
        return redirect('connections')

    return render(request, 'connections/connect.html', {
        'platforms': PlatformConnection.PLATFORM_CHOICES,
        'platform_info': PLATFORM_INFO,
    })


@login_required
@subscription_required()
def disconnect_platform_view(request, connection_id):
    if request.method == 'POST':
        connection = get_object_or_404(PlatformConnection, id=connection_id, user=request.user)
        platform_name = connection.get_platform_display()
        connection.delete()
        messages.success(request, f'{platform_name} disconnected successfully.')
    return redirect('connections')


@login_required
def sync_connection_view(request, connection_id):
    if request.method != 'POST':
        return redirect('connections')

    connection = get_object_or_404(PlatformConnection, id=connection_id, user=request.user)
    result = sync_platform(connection)

    tx_count = len(result.get("transactions", []))
    msg_count = len(result.get("messages", []))

    parts = []
    if tx_count:
        parts.append(f"{tx_count} transactions")
    if msg_count:
        parts.append(f"{msg_count} messages")

    if parts:
        messages.success(request, f'Synced {", ".join(parts)} from {connection.get_platform_display()}!')
    else:
        messages.success(request, f'{connection.get_platform_display()} synced successfully!')

    return redirect('connections')


@login_required
def inbox_view(request):
    platform_filter = request.GET.get('platform', '')
    inbox_qs = InboxMessage.objects.filter(user=request.user).select_related('connection')
    if platform_filter:
        inbox_qs = inbox_qs.filter(platform=platform_filter)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'mark_read':
            msg_id = request.POST.get('message_id')
            try:
                msg_id = int(msg_id)
            except (TypeError, ValueError):
                return redirect(request.get_full_path())
            InboxMessage.objects.filter(id=msg_id, user=request.user).update(status='read')
            return redirect(request.get_full_path())

        elif action == 'reply':
            msg_id = request.POST.get('message_id')
            template_id = request.POST.get('template_id', '')
            custom_reply = request.POST.get('custom_reply', '').strip()
            msg = get_object_or_404(InboxMessage, id=msg_id, user=request.user)

            if template_id:
                try:
                    tpl = get_object_or_404(MessageTemplate, id=int(template_id), user=request.user)
                except (ValueError, TypeError):
                    messages.error(request, 'Invalid template selected.')
                    return redirect(request.get_full_path())
                reply_content = tpl.content.replace('{{name}}', msg.sender_name).replace('{{business}}', request.user.username)
                msg.replied_with = tpl
            elif custom_reply:
                reply_content = custom_reply
            else:
                messages.error(request, 'Select a template or write a reply.')
                return redirect(request.get_full_path())

            InboxMessage.objects.create(
                user=request.user,
                connection=msg.connection,
                platform=msg.platform,
                sender_name=request.user.username,
                sender_contact=msg.sender_contact,
                subject=f"Re: {msg.subject}" if msg.subject else '',
                content=reply_content,
                direction='outgoing',
                status='read',
            )
            msg.status = 'replied'
            msg.save(update_fields=['status', 'replied_with'])
            messages.success(request, f'Reply sent to {msg.sender_name} via {msg.get_platform_display()}!')
            return redirect(request.get_full_path())

    templates_qs = MessageTemplate.objects.filter(user=request.user)
    inbox_unread_count = inbox_qs.filter(status='unread').count()

    return render(request, 'connections/inbox.html', {
        'inbox_messages': inbox_qs,
        'templates': templates_qs,
        'platform_filter': platform_filter,
        'inbox_unread_count': inbox_unread_count,
        'platform_info': PLATFORM_INFO,
    })


@login_required
@subscription_required()
def templates_view(request):
    templates = MessageTemplate.objects.filter(user=request.user)
    return render(request, 'connections/templates.html', {
        'templates': templates,
    })


@login_required
@subscription_required()
def create_template_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        platform = request.POST.get('platform', '')
        subject = request.POST.get('subject', '').strip()
        content = request.POST.get('content', '').strip()

        if not name or not platform or not content:
            messages.error(request, 'Name, platform, and content are required.')
            return redirect('create_template')

        if MessageTemplate.objects.filter(user=request.user, name=name, platform=platform).exists():
            messages.warning(request, f'A template named "{name}" already exists for {platform}.')
            return redirect('templates')

        MessageTemplate.objects.create(
            user=request.user,
            name=name,
            platform=platform,
            subject=subject,
            content=content,
        )
        messages.success(request, f'Template "{name}" created!')
        return redirect('templates')

    return render(request, 'connections/create_template.html', {
        'platforms': MessageTemplate.PLATFORM_CHOICES,
    })


@login_required
@subscription_required()
def delete_template_view(request, template_id):
    if request.method == 'POST':
        template = get_object_or_404(MessageTemplate, id=template_id, user=request.user)
        template.delete()
        messages.success(request, 'Template deleted.')
    return redirect('templates')
