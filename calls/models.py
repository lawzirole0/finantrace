from django.conf import settings
from django.db import models


class Call(models.Model):
    STATUS_CHOICES = [
        ('ringing', 'Ringing'),
        ('active', 'Active'),
        ('ended', 'Ended'),
        ('missed', 'Missed'),
        ('declined', 'Declined'),
        ('cancelled', 'Cancelled'),
        ('failed', 'Failed'),
    ]

    END_REASONS = (
        'caller_hangup',
        'callee_hangup',
        'declined',
        'cancelled',
        'missed',
        'error',
    )

    caller = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='calls_initiated', db_index=True,
    )
    callee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='calls_received', db_index=True,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ringing', db_index=True)
    offer = models.TextField(blank=True, default='')
    answer = models.TextField(blank=True, default='')
    ice_from_caller = models.JSONField(default=list, blank=True)
    ice_from_callee = models.JSONField(default=list, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    end_reason = models.CharField(max_length=20, blank=True, default='')

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.caller.username} -> {self.callee.username} ({self.status})'