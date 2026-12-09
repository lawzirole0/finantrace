from decimal import Decimal

from django.db import transaction as db_transaction

from .models import PlatformFee, WaitingFee, Wallet, WalletTransaction

WAITING_FEE = Decimal('50')
WAITING_FEE_NOTE = 'Waiting fee — order held up / not delivered'


def get_wallet(user):
    wallet, _ = Wallet.objects.get_or_create(user=user)
    return wallet


def fund_wallet(user, amount, note=''):
    amount = Decimal(amount)
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=user)[0]
        wallet.balance += amount
        wallet.save(update_fields=['balance', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='topup', direction='credit', amount=amount,
            balance_after=wallet.balance, held_after=wallet.held,
            note=note or 'Wallet top-up',
        )
    return wallet


def hold_from_wallet(user, amount, delivery=None, hire=None, note=''):
    """Move ``amount`` from the user's available balance into escrow."""
    amount = Decimal(amount)
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=user)[0]
        if wallet.balance < amount:
            return wallet, False
        wallet.balance -= amount
        wallet.held += amount
        wallet.save(update_fields=['balance', 'held', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='hold', direction='debit', amount=amount,
            balance_after=wallet.balance, held_after=wallet.held,
            delivery=delivery, hire=hire, note=note or 'Paid into escrow',
        )
    return wallet, True


def hold_external(user, amount, delivery=None, hire=None, note=''):
    """Put ``amount`` into escrow when real money arrived via a gateway
    (Flutterwave). The wallet balance is untouched — only escrow grows."""
    amount = Decimal(amount)
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=user)[0]
        wallet.held += amount
        wallet.save(update_fields=['held', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='hold', direction='credit', amount=amount,
            balance_after=wallet.balance, held_after=wallet.held,
            delivery=delivery, hire=hire, note=note or 'Paid into escrow',
        )
    return wallet


def release_escrow(payer, payee, amount, delivery=None, hire=None, note=''):
    """Move ``amount`` from the payer's escrow into the payee's available balance."""
    amount = Decimal(amount)
    with db_transaction.atomic():
        payer_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=payer)
        payee_wallet = Wallet.objects.select_for_update().get_or_create(user=payee)[0]
        payer_wallet.held -= amount
        payer_wallet.spent += amount
        payer_wallet.save(update_fields=['held', 'spent', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=payer_wallet, kind='release', direction='debit', amount=amount,
            balance_after=payer_wallet.balance, held_after=payer_wallet.held,
            delivery=delivery, hire=hire, note=f"Paid to {payee.username}: {note or ''}",
        )
        payee_wallet.balance += amount
        payee_wallet.earned += amount
        payee_wallet.save(update_fields=['balance', 'earned', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=payee_wallet, kind='release', direction='credit', amount=amount,
            balance_after=payee_wallet.balance, held_after=payee_wallet.held,
            delivery=delivery, hire=hire, note=f"Received from {payer.username}: {note or ''}",
        )
    return payee_wallet


def release_escrow_commissioned(payer, payee, amount, commission, delivery=None, hire=None, note=''):
    """Release escrow to the payee minus the platform commission.

    The full ``amount`` leaves the payer's escrow; the payee receives
    ``amount - commission`` in their available balance, and the commission is
    recorded as a PlatformFee plus a 'fee' debit on the payee's ledger.
    """
    amount = Decimal(amount)
    commission = Decimal(commission)
    payout = amount - commission
    if payout < 0:
        payout = Decimal('0')
    with db_transaction.atomic():
        payer_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=payer)
        payee_wallet = Wallet.objects.select_for_update().get_or_create(user=payee)[0]
        payer_wallet.held -= amount
        payer_wallet.spent += amount
        payer_wallet.save(update_fields=['held', 'spent', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=payer_wallet, kind='release', direction='debit', amount=amount,
            balance_after=payer_wallet.balance, held_after=payer_wallet.held,
            delivery=delivery, hire=hire, note=f"Paid to {payee.username}: {note or ''}",
        )
        payee_wallet.balance += payout
        payee_wallet.earned += payout
        payee_wallet.save(update_fields=['balance', 'earned', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=payee_wallet, kind='release', direction='credit', amount=payout,
            balance_after=payee_wallet.balance, held_after=payee_wallet.held,
            delivery=delivery, hire=hire, note=f"Received from {payer.username}: {note or ''}",
        )
        if commission > 0:
            WalletTransaction.objects.create(
                wallet=payee_wallet, kind='fee', direction='debit', amount=commission,
                balance_after=payee_wallet.balance, held_after=payee_wallet.held,
                delivery=delivery, hire=hire, note='Platform fee',
            )
            PlatformFee.objects.create(
                kind='hire' if hire else 'delivery', hire=hire, delivery=delivery,
                amount=commission, status='collected',
            )
    return payee_wallet


def refund_escrow(payer, amount, delivery=None, hire=None, note=''):
    """Move ``amount`` from the payer's escrow back to their available balance."""
    amount = Decimal(amount)
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=payer)[0]
        wallet.held -= amount
        wallet.balance += amount
        wallet.save(update_fields=['held', 'balance', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='refund', direction='credit', amount=amount,
            balance_after=wallet.balance, held_after=wallet.held,
            delivery=delivery, hire=hire, note=note or 'Escrow refund',
        )
    return wallet


def refund_escrow_commissioned(payer, amount, commission, delivery=None, hire=None, note=''):
    """Refund escrow to the payer while keeping ``commission`` as a platform fee.

    The payer's full escrow (``amount``) leaves the held bucket, but only
    ``amount - commission`` is returned to their available balance. The kept
    commission is recorded as a collected ``PlatformFee`` plus a 'fee' memo on
    the payer's ledger. Used for admin-approved dispute refunds.
    """
    amount = Decimal(amount)
    commission = Decimal(commission or 0)
    refund = amount - commission
    if refund < 0:
        refund = Decimal('0')
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=payer)[0]
        wallet.held -= amount
        wallet.balance += refund
        wallet.save(update_fields=['held', 'balance', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='refund', direction='credit', amount=refund,
            balance_after=wallet.balance, held_after=wallet.held,
            delivery=delivery, hire=hire, note=note or 'Dispute refund',
        )
        if commission > 0:
            WalletTransaction.objects.create(
                wallet=wallet, kind='fee', direction='debit', amount=commission,
                balance_after=wallet.balance, held_after=wallet.held,
                delivery=delivery, hire=hire, note='Platform fee (kept on refund)',
            )
            PlatformFee.objects.create(
                kind='hire' if hire else 'delivery', hire=hire, delivery=delivery,
                amount=commission, status='collected',
            )
    return wallet


def charge_waiting_fee(worker, delivery=None, hire=None, note=''):
    """Charge the worker's own wallet balance a ₦50 waiting fee.

    Used when a worker keeps a client waiting / fails to deliver on an order
    they committed to (escrow has already been refunded to the client, so the
    penalty is deducted from the worker's available balance). Returns the
    worker's wallet.
    """
    amount = WAITING_FEE
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get_or_create(user=worker)[0]
        wallet.balance -= amount
        wallet.save(update_fields=['balance', 'updated_at'])
        WalletTransaction.objects.create(
            wallet=wallet, kind='waiting_fee', direction='debit', amount=amount,
            balance_after=wallet.balance, held_after=wallet.held,
            delivery=delivery, hire=hire, note=note or WAITING_FEE_NOTE,
        )
        WaitingFee.objects.create(
            hire=hire, delivery=delivery, amount=amount, status='collected',
        )
    return wallet
