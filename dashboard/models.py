from django.db import models
from django.conf import settings
from django.utils import timezone


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('streak', 'Streak Milestone'),
        ('daily', 'Daily Check-in'),
        ('tax', 'Tax Reminder'),
        ('tip', 'Business Tip'),
        ('goal', 'Goal Progress'),
        ('delivery', 'Market Delivery'),
        ('skill', 'Market Skill'),
        ('system', 'System Update'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    icon = models.CharField(max_length=50, default='notifications')
    color = models.CharField(max_length=20, default='#0043ce')
    action_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read'], name='notif_user_unread_idx'),
            models.Index(fields=['user', '-created_at'], name='notif_user_date_idx'),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.title}'

    def mark_read(self):
        self.is_read = True
        self.save(update_fields=['is_read'])


class DailyCheckIn(models.Model):
    MOOD_CHOICES = [
        ('great', 'Great'),
        ('good', 'Good'),
        ('okay', 'Okay'),
        ('rough', 'Rough'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_checkins')
    date = models.DateField(default=timezone.localdate)
    mood = models.CharField(max_length=10, choices=MOOD_CHOICES, blank=True)
    note = models.TextField(blank=True)
    win = models.CharField(max_length=300, blank=True, help_text='One thing you achieved today')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ['user', 'date']
        ordering = ['-date']

    def __str__(self):
        return f'{self.user.username} - {self.date}'
