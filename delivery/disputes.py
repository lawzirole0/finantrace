"""Admin-driven dispute resolution.

A client "reject" no longer refunds automatically. The order is frozen in the
``disputed`` state with the money still held in escrow, and an admin decides the
outcome: refund the client (keeping the platform fee) or release payment to the
worker/rider. Both outcomes keep the platform commission.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.utils import timezone

from dashboard.services.notifications import create_notification
from payments.services.flutterwave import (
    FlutterwaveError,
    dispatch_worker_payout,
    refund_payment,
)
from wallet.models import PlatformFee
from wallet.services import (
    refund_escrow_commissioned,
    release_escrow_commissioned,
)

from .helpers import _record_event, _record_hire_event


def notify_staff(title, message, icon='gavel', color='#ba1a1a'):
    """Drop a notification into every staff member's inbox."""
    for staff in User.objects.filter(is_staff=True):
        create_notification(staff, 'dispute', title, message, icon=icon, color=color)


def _fee(obj):
    return Decimal(getattr(obj, 'commission', 0) or 0)


def _amount(obj):
    return Decimal(getattr(obj, 'escrow_amount', 0) or 0)


# ---------------------------------------------------------------------------
# Skill orders (HireRequest)
# ---------------------------------------------------------------------------

def resolve_hire_refund(hire, by_user=None):
    """Refund the client — keeping the platform commission — and close the order."""
    amount = _amount(hire)
    fee = _fee(hire)
    net = amount - fee if amount > fee else Decimal('0')
    worker = hire.skill.user

    if hire.payment_status == 'held' and amount > 0:
        if hire.payment_method == 'flutterwave':
            payment = hire.flutterwave_payments.filter(status='success').order_by('id').first()
            if payment is not None:
                refund_payment(
                    payment, commission=fee,
                    note=f'Dispute refund for order #{hire.id}',
                )
            else:
                refund_escrow_commissioned(
                    hire.client, amount, fee, hire=hire,
                    note=f'Dispute refund for order #{hire.id}',
                )
        else:
            refund_escrow_commissioned(
                hire.client, amount, fee, hire=hire,
                note=f'Dispute refund for order #{hire.id}',
            )
        hire.payment_status = 'refunded'
    elif hire.payment_method == 'bank_transfer' and hire.payment_status in ('none', 'held'):
        if amount > 0 and fee > 0:
            PlatformFee.objects.create(kind='hire', hire=hire, amount=fee, status='collected')
        hire.payment_status = 'refunded'

    hire.status = 'cancelled'
    hire.dispute_resolution = 'refunded'
    hire.dispute_resolved_at = timezone.now()
    hire.save()
    _record_hire_event(
        hire, 'cancelled',
        f'Dispute resolved: refunded \u20a6{net} to the client (\u20a6{fee} platform fee kept).',
    )
    create_notification(
        hire.client, 'skill',
        f'Dispute resolved — \u20a6{net} refunded',
        f'Your dispute on order #{hire.id} ("{hire.item}") was reviewed. \u20a6{net} was returned to you and the \u20a6{fee} platform fee was kept.',
        icon='account_balance_wallet', color='#006e2f',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    create_notification(
        worker, 'skill',
        f'Dispute resolved: {hire.skill.title}',
        f'The dispute on order #{hire.id} ("{hire.item}") was reviewed and refunded to the client.',
        icon='gavel', color='#ba1a1a',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    return hire


def resolve_hire_release(hire, by_user=None):
    """Release the escrow to the worker (keeping the commission) and complete the order."""
    amount = _amount(hire)
    fee = _fee(hire)
    net = amount - fee if amount > fee else Decimal('0')
    worker = hire.skill.user

    if hire.payment_status == 'held' and amount > 0:
        release_escrow_commissioned(
            hire.client, worker, amount, fee, hire=hire,
            note=f'Dispute #{hire.id} resolved in the worker\u2019s favour',
        )
        hire.payment_status = 'released'
        if hire.payment_method == 'flutterwave':
            try:
                dispatch_worker_payout(hire)
            except FlutterwaveError:
                pass
    elif hire.payment_method == 'bank_transfer' and hire.payment_status in ('none', 'held'):
        hire.payment_status = 'released'

    hire.status = 'completed'
    hire.dispute_resolution = 'released'
    hire.dispute_resolved_at = timezone.now()
    hire.save()
    _record_hire_event(
        hire, 'completed',
        f'Dispute resolved: released \u20a6{net} to the worker (\u20a6{fee} platform fee kept).',
    )
    create_notification(
        worker, 'skill',
        f'Dispute resolved — \u20a6{net} released',
        f'The dispute on order #{hire.id} ("{hire.item}") was resolved in your favour. \u20a6{net} was released to you.',
        icon='account_balance_wallet', color='#006e2f',
        action_url='/wallet/',
    )
    create_notification(
        hire.client, 'skill',
        f'Dispute resolved: {hire.skill.title}',
        f'The dispute on order #{hire.id} ("{hire.item}") was reviewed and payment was released to the worker.',
        icon='gavel', color='#ba1a1a',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    return hire


# ---------------------------------------------------------------------------
# Deliveries
# ---------------------------------------------------------------------------

def resolve_delivery_refund(delivery, by_user=None):
    """Refund the poster — keeping the platform commission — and close the delivery."""
    amount = _amount(delivery)
    fee = _fee(delivery)
    net = amount - fee if amount > fee else Decimal('0')
    rider = delivery.rider

    if delivery.payment_status == 'held' and amount > 0:
        refund_escrow_commissioned(
            delivery.poster, amount, fee, delivery=delivery,
            note=f'Dispute refund for delivery {delivery.tracking_number}',
        )
        delivery.payment_status = 'refunded'
    elif delivery.payment_method == 'bank_transfer' and delivery.payment_status in ('none', 'held'):
        if amount > 0 and fee > 0:
            PlatformFee.objects.create(kind='delivery', delivery=delivery, amount=fee, status='collected')
        delivery.payment_status = 'refunded'

    delivery.status = 'cancelled'
    delivery.dispute_resolution = 'refunded'
    delivery.dispute_resolved_at = timezone.now()
    delivery.save()
    _record_event(
        delivery, 'cancelled',
        f'Dispute resolved: refunded \u20a6{net} to the poster (\u20a6{fee} platform fee kept).',
    )
    create_notification(
        delivery.poster, 'delivery',
        f'Dispute resolved — \u20a6{net} refunded',
        f'Your dispute on delivery {delivery.tracking_number} was reviewed. \u20a6{net} was returned and the \u20a6{fee} platform fee was kept.',
        icon='account_balance_wallet', color='#006e2f',
        action_url=f'/delivery/{delivery.tracking_number}/',
    )
    if rider:
        create_notification(
            rider, 'delivery',
            f'Dispute resolved: {delivery.tracking_number}',
            'The dispute on your delivery was reviewed and refunded to the poster.',
            icon='gavel', color='#ba1a1a',
            action_url=f'/delivery/{delivery.tracking_number}/',
        )
    return delivery


def resolve_delivery_release(delivery, by_user=None):
    """Release the escrow to the rider (keeping the commission) and complete the delivery."""
    amount = _amount(delivery)
    fee = _fee(delivery)
    net = amount - fee if amount > fee else Decimal('0')
    rider = delivery.rider

    if delivery.payment_status == 'held' and amount > 0 and rider is not None:
        release_escrow_commissioned(
            delivery.poster, rider, amount, fee, delivery=delivery,
            note=f'Dispute on {delivery.tracking_number} resolved in the rider\u2019s favour',
        )
        delivery.payment_status = 'released'
    elif delivery.payment_method == 'bank_transfer' and delivery.payment_status in ('none', 'held'):
        delivery.payment_status = 'released'

    delivery.status = 'delivered'
    delivery.dispute_resolution = 'released'
    delivery.dispute_resolved_at = timezone.now()
    delivery.save()
    _record_event(
        delivery, 'delivered',
        f'Dispute resolved: released \u20a6{net} to the rider (\u20a6{fee} platform fee kept).',
    )
    if rider:
        create_notification(
            rider, 'delivery',
            f'Dispute resolved — \u20a6{net} released',
            f'The dispute on delivery {delivery.tracking_number} was resolved in your favour. \u20a6{net} was released.',
            icon='account_balance_wallet', color='#006e2f',
            action_url='/wallet/',
        )
    create_notification(
        delivery.poster, 'delivery',
        f'Dispute resolved: {delivery.tracking_number}',
        'The dispute on your delivery was reviewed and payment was released to the rider.',
        icon='gavel', color='#ba1a1a',
        action_url=f'/delivery/{delivery.tracking_number}/',
    )
    return delivery
