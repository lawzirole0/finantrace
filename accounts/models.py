from django.db import models
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .currencies import (
    CURRENCY_CHOICES,
    CURRENCY_SYMBOLS,
    COUNTRY_CHOICES,
    currency_for_country,
)
from .states import NIGERIAN_STATES
from delivery.models import PEOPLE_NEAR_CACHE_KEY

LANGUAGE_CHOICES = [
    ('english', 'English'),
    ('pidgin', 'Pidgin'),
]

BUSINESS_TYPE_CHOICES = [
    ('individual_freelancer', 'Freelancer / Sole Proprietor'),
    ('registered_business', 'Registered Business (BN)'),
    ('company_ltd', 'Limited Liability Company (LTD)'),
]

ROLE_CHOICES = [
    ('worker', 'Worker — I provide services'),
    ('client', 'Client — I need services'),
    ('both', 'Worker & Client — both'),
]

TRANSPORT_CHOICES = [
    ('bike', 'Bike (okada)'),
    ('bicycle', 'Bicycle'),
    ('car', 'Car'),
    ('foot', 'On foot'),
]

class UserProfile(models.Model):
    PROFESSION_CHOICES = [
        ('freelancer', 'Freelancer'),
        ('retail', 'Retail'),
        ('service', 'Service'),
        ('food', 'Food'),
        ('creator', 'Creator'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', db_index=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='both', help_text="Whether you provide services, need services, or both", db_index=True)
    profession = models.CharField(max_length=20, choices=PROFESSION_CHOICES, default='freelancer', db_index=True)
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    country = models.CharField(
        max_length=2, choices=COUNTRY_CHOICES, blank=True, default='NG',
        help_text="Your country (ISO code). Picks your money automatically.",
    )
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='english')
    business_type = models.CharField(max_length=30, choices=BUSINESS_TYPE_CHOICES, default='individual_freelancer')
    state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', help_text="Your home state in Nigeria", db_index=True)
    area = models.CharField(max_length=100, blank=True, default='', help_text="Your home area/town within your state")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Your exact map location (from your device)")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Your exact map location (from your device)")
    phone = models.CharField(max_length=20, blank=True, default='', help_text="Phone number clients or workers can reach you on")
    bio = models.TextField(blank=True, default='', help_text="Short intro about you and your work")
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True, help_text="How many years you've been doing this work")
    email_verified = models.BooleanField(default=False, help_text="Whether the user confirmed their email address")
    show_phone = models.BooleanField(default=True, help_text="Whether your phone number is visible to others in the Market")
    available_now = models.BooleanField(default=False, help_text="Mark yourself online and ready to pick up deliveries", db_index=True)
    transport = models.CharField(
        max_length=10, choices=TRANSPORT_CHOICES, blank=True, default='',
        help_text="How you deliver — so clients know what to expect (bike, bicycle, car)",
    )
    trial_uses_remaining = models.IntegerField(default=3)
    device_id = models.CharField(max_length=100, blank=True, null=True)
    subscription_status = models.CharField(max_length=20, default='free', db_index=True)
    warnings_count = models.PositiveSmallIntegerField(default=0, help_text="Number of active moderation warnings")
    is_suspended = models.BooleanField(default=False, help_text="Account suspended from marketplace actions")
    suspended_until = models.DateTimeField(null=True, blank=True, help_text="Auto-unsuspend after this date (blank = permanent)")
    suspended_reason = models.CharField(max_length=255, blank=True, help_text="Reason for suspension shown to the user")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'profession']),
            models.Index(fields=['subscription_status', 'profession']),
            models.Index(fields=['state', 'role']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.profession}"

    def save(self, *args, **kwargs):
        derive = False
        if self.country:
            if not self.pk:
                derive = True
            else:
                current_country = (
                    type(self).objects.filter(pk=self.pk).values_list('country', flat=True).first()
                )
                derive = current_country is not None and current_country != self.country
        if derive:
            country_currency = currency_for_country(self.country)
            if country_currency:
                self.currency = country_currency
        super().save(*args, **kwargs)

    @property
    def trial_uses_percent(self):
        return (self.trial_uses_remaining / 3) * 100

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=UserProfile)
@receiver(post_delete, sender=UserProfile)
def _invalidate_people_near_cache(sender, instance, **kwargs):
    cache.delete(PEOPLE_NEAR_CACHE_KEY)
