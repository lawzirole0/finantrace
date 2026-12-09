from django.db import models
from django.contrib.auth.models import User
import json

class PlatformConnection(models.Model):
    PLATFORM_CHOICES = [
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('x', 'X (Twitter)'),
        ('tiktok', 'TikTok'),
        ('youtube', 'YouTube'),
        ('telegram', 'Telegram'),
        ('pinterest', 'Pinterest'),
        ('snapchat', 'Snapchat'),
        ('linkedin', 'LinkedIn'),
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('shopify', 'Shopify'),
        ('etsy', 'Etsy'),
        ('square', 'Square'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='connections', db_index=True)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, db_index=True)
    label = models.CharField(max_length=100, blank=True, help_text="Friendly name for this connection")
    access_token = models.TextField(blank=True)
    refresh_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    account_id = models.CharField(max_length=200, blank=True)
    account_name = models.CharField(max_length=200, blank=True)
    account_email = models.EmailField(max_length=200, blank=True)
    metadata = models.TextField(blank=True, help_text="JSON blob for platform-specific data")
    is_active = models.BooleanField(default=True, db_index=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'platform', 'account_id']
        ordering = ['platform', 'account_name']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['platform', 'is_active']),
            models.Index(fields=['user', 'last_synced_at']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.get_platform_display()} ({self.account_name or self.account_id})"

    def get_metadata_dict(self):
        if self.metadata:
            try:
                return json.loads(self.metadata)
            except json.JSONDecodeError:
                return {}
        return {}

    def set_metadata_dict(self, data):
        self.metadata = json.dumps(data)


class MessageTemplate(models.Model):
    PLATFORM_CHOICES = [
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('x', 'X (Twitter)'),
        ('tiktok', 'TikTok'),
        ('youtube', 'YouTube'),
        ('telegram', 'Telegram'),
        ('pinterest', 'Pinterest'),
        ('snapchat', 'Snapchat'),
        ('linkedin', 'LinkedIn'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_templates')
    name = models.CharField(max_length=100)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    subject = models.CharField(max_length=200, blank=True, help_text="Subject line (for email)")
    content = models.TextField(help_text="Message content. Use {{name}} for recipient name, {{business}} for your business name.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['platform', 'name']
        unique_together = ['user', 'name', 'platform']

    def __str__(self):
        return f"[{self.get_platform_display()}] {self.name}"


class InboxMessage(models.Model):
    DIRECTION_CHOICES = [
        ('incoming', 'Incoming'),
        ('outgoing', 'Outgoing'),
    ]
    STATUS_CHOICES = [
        ('unread', 'Unread'),
        ('read', 'Read'),
        ('replied', 'Replied'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='inbox_messages')
    connection = models.ForeignKey(PlatformConnection, on_delete=models.SET_NULL, null=True, blank=True, related_name='messages')
    platform = models.CharField(max_length=20, choices=PlatformConnection.PLATFORM_CHOICES)
    sender_name = models.CharField(max_length=200, blank=True)
    sender_contact = models.CharField(max_length=200, blank=True, help_text="Phone number, email, or username")
    subject = models.CharField(max_length=300, blank=True)
    content = models.TextField()
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES, default='incoming')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unread')
    replied_with = models.ForeignKey(MessageTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'platform']),
        ]

    def __str__(self):
        return f"[{self.get_platform_display()}] {self.sender_name}: {self.content[:50]}"
