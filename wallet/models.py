from django.contrib.auth.models import User
from django.db import models


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet', db_index=True)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Available funds (₦)")
    held = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Funds currently in escrow (₦)")
    earned = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Lifetime money received (₦)")
    spent = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Lifetime money paid out (₦)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} — ₦{self.balance}"

    @property
    def total(self):
        return self.balance + self.held


class WalletTransaction(models.Model):
    KIND_CHOICES = [
        ('topup', 'Wallet Top-up'),
        ('hold', 'Paid Into Escrow'),
        ('release', 'Escrow Paid Out'),
        ('refund', 'Escrow Refund'),
        ('fee', 'Platform Fee'),
        ('waiting_fee', 'Waiting Fee'),
    ]

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions', db_index=True)
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, db_index=True)
    direction = models.CharField(
        max_length=6,
        choices=[('credit', 'Credit'), ('debit', 'Debit')],
        default='credit',
        help_text="Whether this transaction adds to (credit) or removes from (debit) the wallet's money",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Available balance after this transaction")
    held_after = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Escrow balance after this transaction")
    delivery = models.ForeignKey('delivery.Delivery', on_delete=models.SET_NULL, null=True, blank=True, related_name='wallet_transactions')
    hire = models.ForeignKey('delivery.HireRequest', on_delete=models.SET_NULL, null=True, blank=True, related_name='wallet_transactions')
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['kind', '-created_at']),
        ]

    def __str__(self):
        return f"{self.wallet.user.username} — {self.get_kind_display()} ₦{self.amount}"


class PlatformFee(models.Model):
    """Revenue record for the ₦ fee taken from escrow on client approval."""

    KIND_CHOICES = [
        ('hire', 'Skill Order Fee'),
        ('delivery', 'Delivery Fee'),
    ]
    STATUS_CHOICES = [
        ('collected', 'Collected'),
        ('waived', 'Waived'),
    ]

    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default='hire', db_index=True)
    hire = models.ForeignKey('delivery.HireRequest', on_delete=models.SET_NULL, null=True, blank=True, related_name='platform_fees')
    delivery = models.ForeignKey('delivery.Delivery', on_delete=models.SET_NULL, null=True, blank=True, related_name='platform_fees')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='collected')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['kind', '-created_at']),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} — ₦{self.amount}"


class WaitingFee(models.Model):
    """Revenue record for the ₦50 fee charged to a worker who kept a client
    waiting / failed to deliver on an order they committed to."""

    STATUS_CHOICES = [
        ('collected', 'Collected'),
        ('waived', 'Waived'),
    ]

    hire = models.ForeignKey('delivery.HireRequest', on_delete=models.SET_NULL, null=True, blank=True, related_name='waiting_fees')
    delivery = models.ForeignKey('delivery.Delivery', on_delete=models.SET_NULL, null=True, blank=True, related_name='waiting_fees')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='collected')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f"Waiting Fee — ₦{self.amount}"
