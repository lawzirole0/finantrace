"""Flutterwave payment gateway integration.

Standard checkout, transaction verification, refunds, worker bank-code
resolution and worker payouts via Transfers. All real-money moves run
through the v3 API; in-app escrow/wallet state is kept in sync so the
existing ledger and commission logic keeps working unchanged.
"""
import re
import uuid
from decimal import Decimal, ROUND_DOWN

import requests
from django.conf import settings
from django.core.cache import cache
from django.db import transaction as db_transaction
from django.utils import timezone

from dashboard.services.notifications import create_notification
from wallet.services import hold_external, refund_escrow, refund_escrow_commissioned

FLW_BASE_URL = 'https://api.flutterwave.com/v3'
BANKS_CACHE_KEY = 'finantrace:flw:banks'
BANKS_CACHE_TTL = 60 * 60 * 24


class FlutterwaveError(Exception):
    """Raised when the Flutterwave API call itself fails."""


def _secret():
    return settings.FLW_SECRET_KEY


def _int_naira(amount):
    """Flutterwave NGN amounts are whole naira — truncate kobo."""
    return int(Decimal(amount).quantize(Decimal('1'), rounding=ROUND_DOWN))


def _headers():
    if not _secret():
        raise FlutterwaveError('Flutterwave is not configured yet. Set your FLW_SECRET_KEY.')
    return {
        'Authorization': f'Bearer {_secret()}',
        'Content-Type': 'application/json',
    }


def _post(path, payload):
    try:
        resp = requests.post(FLW_BASE_URL + path, json=payload, headers=_headers(), timeout=20)
    except requests.RequestException as exc:
        raise FlutterwaveError(f'Could not reach Flutterwave: {exc}') from exc
    try:
        body = resp.json()
    except ValueError as exc:
        raise FlutterwaveError(f'Flutterwave returned a bad response ({resp.status_code}).') from exc
    if not body.get('status') in ('success', 'successful'):
        message = body.get('message') or resp.text[:200]
        raise FlutterwaveError(f"Flutterwave error ({body.get('status')}): {message}")
    return body


def _get(path):
    try:
        resp = requests.get(FLW_BASE_URL + path, headers=_headers(), timeout=20)
    except requests.RequestException as exc:
        raise FlutterwaveError(f'Could not reach Flutterwave: {exc}') from exc
    try:
        body = resp.json()
    except ValueError as exc:
        raise FlutterwaveError(f'Flutterwave returned a bad response ({resp.status_code}).') from exc
    return body


def initialize_checkout(user, hire, redirect_url):
    """Create/reset a FlutterwavePayment and initialize a checkout link.

    Returns (payment, checkout_link) or (payment, None) when the order is
    already paid. Raises FlutterwaveError if the gateway call fails.
    """
    from payments.models import FlutterwavePayment

    amount = Decimal(hire.escrow_amount)
    if amount <= 0:
        return None, None
    if hire.payment_status in ('held', 'released', 'refunded'):
        return None, None

    payment = FlutterwavePayment.objects.filter(hire=hire, status='success').order_by('id').first()
    if payment:
        return payment, None

    payment = FlutterwavePayment.objects.filter(hire=hire, status='pending').order_by('id').last()
    if payment is None:
        payment = FlutterwavePayment(user=user, hire=hire, amount=amount, currency=settings.FLW_DEFAULT_CURRENCY)
    payment.user = user
    payment.amount = amount
    payment.currency = settings.FLW_DEFAULT_CURRENCY
    payment.tx_ref = f'FT-{hire.id}-{uuid.uuid4().hex[:8].upper()}'
    payment.status = 'pending'
    payment.error_message = ''
    payment.save()
    profile = getattr(user, 'profile', None)
    customer = {
        'email': user.email,
        'name': f"{user.first_name} {user.last_name}".strip() or user.username,
        'phonenumber': profile.phone if profile and profile.phone else '',
    }
    body = _post('/payments', {
        'tx_ref': payment.tx_ref,
        'amount': _int_naira(amount),
        'currency': settings.FLW_DEFAULT_CURRENCY,
        'redirect_url': redirect_url,
        'customer': customer,
        'customizations': {
            'title': 'finanTrace skill order',
            'description': f'Order #{hire.id}: {hire.item}',
        },
        'meta': {'hire_id': str(hire.id)},
    })
    data = body.get('data') or {}
    link = data.get('link')
    if not link:
        payment.status = 'failed'
        payment.error_message = body.get('message', '')
        payment.save(update_fields=['status', 'error_message', 'updated_at'])
        raise FlutterwaveError(f"Flutterwave did not return a checkout link. {body.get('message', '')}".strip())
    payment.flutterwave_charge_id = str(data.get('id', ''))
    payment.save(update_fields=['flutterwave_charge_id', 'updated_at'])
    return payment, link


def verify_transaction(transaction_id):
    """Verify a Flutterwave transaction and return its data dict."""
    data = (_get(f'/transactions/{transaction_id}/verify') or {}).get('data') or {}
    return data


def process_charge_completed(payment, transaction_data):
    """Mark a pending payment as held after a successful Flutterwave charge.

    Idempotent — a payment already marked success is left untouched.
    Returns the payment.
    """
    if payment.status == 'success':
        return payment
    hire = payment.hire
    status = (transaction_data.get('status') or '').lower()
    amount = Decimal(str(transaction_data.get('amount') or 0))
    currency = transaction_data.get('currency') or ''
    if status != 'successful':
        payment.status = 'failed'
        payment.fwtxn_id = str(transaction_data.get('id') or '')
        payment.error_message = f'Transaction not successful ({status}).'
        payment.save(update_fields=['status', 'fwtxn_id', 'error_message', 'updated_at'])
        return payment
    if hire and currency != settings.FLW_DEFAULT_CURRENCY:
        payment.status = 'failed'
        payment.fwtxn_id = str(transaction_data.get('id') or '')
        payment.error_message = f'Wrong currency: expected {settings.FLW_DEFAULT_CURRENCY}, got {currency}.'
        payment.save(update_fields=['status', 'fwtxn_id', 'error_message', 'updated_at'])
        return payment
    if hire and amount < Decimal(hire.escrow_amount):
        payment.status = 'failed'
        payment.fwtxn_id = str(transaction_data.get('id') or '')
        payment.error_message = f'Amount mismatch: expected {hire.escrow_amount}, got {amount}.'
        payment.save(update_fields=['status', 'fwtxn_id', 'error_message', 'updated_at'])
        return payment
    tx_ref = str(transaction_data.get('tx_ref') or '')
    if tx_ref and tx_ref != payment.tx_ref:
        payment.status = 'failed'
        payment.fwtxn_id = str(transaction_data.get('id') or '')
        payment.error_message = 'Transaction reference does not match this order.'
        payment.save(update_fields=['status', 'fwtxn_id', 'error_message', 'updated_at'])
        return payment

    with db_transaction.atomic():
        payment.status = 'success'
        payment.fwtxn_id = str(transaction_data.get('id') or payment.fwtxn_id)
        payment.payment_method = transaction_data.get('payment_type') or ''
        payment.paid_at = timezone.now()
        payment.verified_at = timezone.now()
        payment.error_message = ''
        payment.save(update_fields=[
            'status', 'fwtxn_id', 'payment_method', 'paid_at', 'verified_at',
            'error_message', 'updated_at',
        ])
        if hire:
            hold_external(
                payment.user, payment.amount, hire=hire,
                note=f'Flutterwave payment for order #{hire.id}',
            )
            if hire.payment_status not in ('held', 'released', 'refunded'):
                hire.payment_status = 'held'
                hire.save(update_fields=['payment_status', 'updated_at'])
        create_notification(
            payment.user, 'skill',
            f'Payment received \u2013 \u20a6{payment.amount}',
            f"Your Flutterwave payment for order #{hire.id if hire else ''} succeeded. It is held in escrow until the work is approved.",
            icon='account_balance_wallet', color='#006e2f',
            action_url=f'/delivery/orders/{hire.id}/' if hire else '/wallet/',
        )
    return payment


def refund_payment(payment, note='', commission=None):
    """Flutterwave-refund a successful payment and mirror it in-app.

    By default the full amount is refunded. Pass ``commission`` to keep the
    platform's fee: the payer is refunded ``payment.amount - commission`` and
    that fee is booked as a collected PlatformFee (used by admin dispute
    resolutions).

    Returns True on success. Raises FlutterwaveError if the gateway refund
    fails (the in-app state is left untouched in that case).
    """
    if payment.status == 'refunded':
        return True
    if payment.status != 'success':
        return False
    if not payment.fwtxn_id:
        raise FlutterwaveError('Cannot refund a transaction without a Flutterwave ID.')
    total = Decimal(payment.amount)
    commission = Decimal(commission or 0)
    refund_amount = total - commission
    if refund_amount < 0:
        refund_amount = Decimal('0')
    _post(f'/transactions/{payment.fwtxn_id}/refund', {'amount': _int_naira(refund_amount)})
    with db_transaction.atomic():
        payment.status = 'refunded'
        payment.updated_at = timezone.now()
        payment.save(update_fields=['status', 'updated_at'])
        if payment.hire:
            if commission > 0:
                refund_escrow_commissioned(
                    payment.user, total, commission, hire=payment.hire,
                    note=note or f'Flutterwave dispute refund for order #{payment.hire_id}',
                )
            else:
                refund_escrow(
                    payment.user, total, hire=payment.hire,
                    note=note or f'Flutterwave refund for order #{payment.hire_id}',
                )
            if payment.hire.payment_status in ('held',):
                payment.hire.payment_status = 'refunded'
                payment.hire.save(update_fields=['payment_status', 'updated_at'])
    create_notification(
        payment.user, 'skill',
        f'\u20a6{refund_amount} refunded',
        f"Your payment for order #{payment.hire_id if payment.hire else '-'} was refunded.",
        icon='account_balance_wallet', color='#006e2f',
        action_url='/wallet/',
    )
    return True


def resolve_bank_code(bank_name):
    """Return the Flutterwave bank code for a bank name (cached lookup)."""
    if not bank_name:
        return ''
    norm = re.sub(r'[^a-z0-9]', '', bank_name.lower())
    if not norm:
        return ''
    try:
        banks = cache.get(BANKS_CACHE_KEY)
        if banks is None:
            banks = (_get('/banks/NG?country=NG') or {}).get('data') or []
            cache.set(BANKS_CACHE_KEY, banks, BANKS_CACHE_TTL)
    except FlutterwaveError:
        return ''
    for bank in banks:
        name = re.sub(r'[^a-z0-9]', '', (bank.get('name') or '').lower())
        if norm in name or name in norm:
            return str(bank.get('code') or '')
    return ''


def _payout_payment_for(hire):
    from payments.models import FlutterwavePayment
    return FlutterwavePayment.objects.filter(
        hire=hire, status='success',
    ).order_by('id').first()


def dispatch_worker_payout(hire, force=False):
    """Transfer the worker's net share (escrow minus the flat ₦700 fee) to their bank.

    The flat fee stays in the owner's Flutterwave balance — it is never
    included in the transfer. Returns (payment, transfer_status):
    'completed', 'pending' (no payout account yet) or 'failed'.
    """
    from payments.models import FlutterwavePayment

    if hire.payment_method != 'flutterwave':
        return None, 'failed'
    payment = _payout_payment_for(hire)
    if not payment:
        return None, 'failed'
    if payment.transfer_status == 'completed' and not force:
        return payment, 'completed'

    worker = hire.skill.user
    payout = getattr(worker, 'payout_account', None)
    if not payout:
        payment.transfer_status = 'pending'
        payment.error_message = 'Worker has no payout account on file.'
        payment.save(update_fields=['transfer_status', 'error_message', 'updated_at'])
        create_notification(
            worker, 'skill',
            f'\u20a6{hire.escrow_amount - hire.commission} payout ready',
            f'Add your payout account in your wallet to receive your payment for order #{hire.id}. Your share (after the {hire.commission} platform fee) will be sent automatically once you do.',
            icon='account_balance_wallet', color='#0043ce',
            action_url='/wallet/',
        )
        return payment, 'pending'

    bank_code = resolve_bank_code(payout.bank_name)
    if not bank_code:
        payment.transfer_status = 'failed'
        payment.error_message = f'Could not map bank "{payout.bank_name}" to a Flutterwave code.'
        payment.save(update_fields=['transfer_status', 'error_message', 'updated_at'])
        return payment, 'failed'

    net = Decimal(hire.escrow_amount) - Decimal(hire.commission)
    if net <= 0:
        payment.transfer_status = 'completed'
        payment.error_message = ''
        payment.save(update_fields=['transfer_status', 'error_message', 'updated_at'])
        return payment, 'completed'

    reference = f'FTX-{hire.id}-{uuid.uuid4().hex[:8].upper()}'
    try:
        body = _post('/transfers', {
            'account_bank': bank_code,
            'account_number': payout.account_number,
            'amount': _int_naira(net),
            'currency': settings.FLW_DEFAULT_CURRENCY,
            'reference': reference,
            'debit_currency': settings.FLW_DEFAULT_CURRENCY,
            'narration': f'finanTrace payout order #{hire.id} ({hire.item})',
        })
    except FlutterwaveError as exc:
        payment.transfer_status = 'failed'
        payment.error_message = str(exc)
        payment.save(update_fields=['transfer_status', 'error_message', 'updated_at'])
        return payment, 'failed'

    data = body.get('data') or {}
    new_status = str(data.get('status') or '').upper()
    payment.transfer_ref = reference
    payment.transfer_amount = net
    payment.transfer_status = 'completed' if new_status in ('NEW', 'SUCCESSFUL') else 'pending'
    payment.transfer_created_at = timezone.now()
    payment.error_message = ''
    payment.save(update_fields=[
        'transfer_ref', 'transfer_amount', 'transfer_status',
        'transfer_created_at', 'error_message', 'updated_at',
    ])
    create_notification(
        worker, 'skill',
        f'\u20a6{net} paid to your bank',
        f'Your payment for order #{hire.id} was sent to your {payout.bank_name} account ({payout.account_number}). The {hire.commission} platform fee was deducted first.',
        icon='account_balance_wallet', color='#006e2f',
        action_url='/wallet/',
    )
    return payment, payment.transfer_status


def dispatch_pending_payouts_for(user):
    """Retry any pending payouts once the worker saves a payout account."""
    from payments.models import FlutterwavePayment
    pending = FlutterwavePayment.objects.filter(
        transfer_status='pending', hire__skill__user=user,
    ).select_related('hire').all()
    results = []
    for payment in pending:
        if payment.hire:
            _, status = dispatch_worker_payout(payment.hire, force=True)
            results.append((payment, status))
    return results