from django.db import models
from django.conf import settings


class Conversation(models.Model):
    user1 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='conversations_as_user1', db_index=True)
    user2 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='conversations_as_user2', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user1', 'user2']
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user1.username} <-> {self.user2.username}'

    def other_user(self, user):
        return self.user2 if user == self.user1 else self.user1

    @classmethod
    def get_or_create_for(cls, u1, u2):
        a, b = sorted([u1, u2], key=lambda u: u.id)
        conv, _ = cls.objects.get_or_create(user1=a, user2=b)
        return conv


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages', db_index=True)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_messages', db_index=True)
    body = models.TextField(max_length=2000)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'is_read']),
        ]

    def __str__(self):
        return f'{self.sender.username}: {self.body[:50]}'
