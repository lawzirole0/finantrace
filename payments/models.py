from django.db import models
from django.contrib.auth.models import User

from accounts.currencies import CURRENCY_CHOICES


class PayoutAccount(models.Model):
    """The operator's bank account — shown on the payment screen after work is done."""
    bank_name = models.CharField(max_length=100)
    account_name = models.CharField(max_length=150)
    account_number = models.CharField(max_length=20)
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    is_active = models.BooleanField(default=False, help_text='Mark active to show it on payment screens')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_active', '-updated_at']
        verbose_name = 'Payout account'
        verbose_name_plural = 'Payout accounts'

    def __str__(self):
        return f"{self.account_name} — {self.bank_name} ({self.account_number})"

    def save(self, *args, **kwargs):
        if self.is_active:
            PayoutAccount.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @classmethod
    def active(cls):
        return cls.objects.filter(is_active=True).first()


class UserPayoutAccount(models.Model):
    """A user's own bank/OPay account — where their payout is sent after work is done."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='payout_account', db_index=True)
    bank_name = models.CharField(max_length=100)
    account_name = models.CharField(max_length=150)
    account_number = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'User payout account'
        verbose_name_plural = 'User payout accounts'

    def __str__(self):
        return f"{self.user.username} — {self.account_name} — {self.bank_name} ({self.account_number})"


def _retry_pending_payouts(sender, instance, created, **kwargs):
    """When a worker saves a payout account, push any awaiting Flutterwave payouts."""
    try:
        from .services.flutterwave import dispatch_pending_payouts_for
        dispatch_pending_payouts_for(instance.user)
    except Exception:
        pass


from django.db.models.signals import post_save

post_save.connect(_retry_pending_payouts, sender=UserPayoutAccount, dispatch_uid='finantrace_flw_payout_retry')


class FlutterwavePayment(models.Model):
    """A Flutterwave checkout for a skill order — payment + worker payout tracking."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    TRANSFER_STATUS_CHOICES = [
        ('', 'None'),
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='flutterwave_payments', db_index=True)
    hire = models.ForeignKey('delivery.HireRequest', on_delete=models.CASCADE, null=True, blank=True, related_name='flutterwave_payments')
    tx_ref = models.CharField(max_length=64, unique=True, db_index=True)
    fwtxn_id = models.CharField(max_length=64, blank=True, default='')
    flutterwave_charge_id = models.CharField(max_length=64, blank=True, default='')
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency = models.CharField(max_length=5, default='NGN')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', db_index=True)
    payment_method = models.CharField(max_length=24, blank=True, default='')
    paid_at = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    transfer_ref = models.CharField(max_length=64, blank=True, default='')
    transfer_status = models.CharField(max_length=12, choices=TRANSFER_STATUS_CHOICES, default='', blank=True, db_index=True)
    transfer_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    transfer_created_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['hire', 'status']),
        ]

    def __str__(self):
        return f"{self.tx_ref} — {self.currency} {self.amount} ({self.status})"


class Subscription(models.Model):
    PLAN_CHOICES = [
        ('free', 'Free'),
        ('startup', 'Startup'),
        ('growing', 'Growing'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription', db_index=True)
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default='free', db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)
    started_at = models.DateTimeField(auto_now_add=True)
    renews_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['plan', 'is_active']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.plan}"
