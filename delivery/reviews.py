"""Proof-of-work review for skill orders (HireRequest).

A worker cannot be paid for a skill job until they submit a written report of
the work done. The report must pass an automated check (long enough, no links,
not spam) and then a staff member approves the work in the admin before the
escrow is released.

Flow:
    in_progress --submit_hire_report--> under_review
    under_review --approve_hire_work--> completed (escrow released, fee kept)
    under_review --reject_hire_report--> in_progress (worker resubmits)
"""
import re
from decimal import Decimal

from django.utils import timezone

from dashboard.services.notifications import create_notification
from payments.services.flutterwave import (
    FlutterwaveError,
    dispatch_worker_payout,
)
from wallet.services import release_escrow_commissioned

from .disputes import notify_staff
from .helpers import _record_hire_event

MIN_REPORT_CHARS = 30
MIN_REPORT_WORDS = 5

_URL_RE = re.compile(
    r'(https?://|www\.|\b[\w-]+\.(?:com|ng|net|org|io|co|info|xyz|link|me|app)\b)',
    re.IGNORECASE,
)
_REPEAT_RE = re.compile(r'(.)\1{6,}')


def review_work_report(text):
    """Automated check of a worker's written report.

    Returns a ``(ok, reason)`` tuple. ``reason`` is an empty string when the
    report is accepted, else a human-readable explanation.
    """
    report = (text or '').strip()
    if not report:
        return False, 'Please write a report of the work you completed.'
    if len(report) < MIN_REPORT_CHARS:
        return False, f'Your report is too short — at least {MIN_REPORT_CHARS} characters.'
    if len(report.split()) < MIN_REPORT_WORDS:
        return False, 'Describe the work in at least a few words.'
    if _URL_RE.search(report):
        return False, 'Links are not allowed in the work report.'
    if _REPEAT_RE.search(report):
        return False, 'Your report looks like spam — please write it properly.'
    return True, ''


def submit_hire_report(hire, report):
    """Automatically review a worker's report and move the order to review.

    Returns ``(ok, reason)``. Does not touch the order when the report fails.
    """
    ok, reason = review_work_report(report)
    if not ok:
        return False, reason
    hire.work_report = (report or '').strip()
    hire.report_submitted_at = timezone.now()
    hire.report_review_note = ''
    hire.status = 'under_review'
    hire.save(update_fields=[
        'work_report', 'report_submitted_at', 'report_review_note',
        'status', 'updated_at',
    ])
    _record_hire_event(
        hire, 'under_review',
        f'Work report submitted by {hire.skill.user.username} — awaiting platform review.',
    )
    notify_staff(
        f'Work review needed: {hire.skill.title}',
        f'{hire.skill.user.username} submitted a report for order #{hire.id} '
        f'("{hire.item}"). Review the work, then approve to release payment or '
        f'return it to the worker.',
        icon='fact_check', color='#0043ce',
    )
    create_notification(
        hire.client, 'skill',
        f'Work submitted for review: {hire.skill.title}',
        f'{hire.skill.user.username} finished "{hire.item}". Our team is reviewing '
        f'the work before any payment is released.',
        icon='fact_check', color='#0043ce',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    return True, ''


def approve_hire_work(hire, by_user=None):
    """Staff approved the work — release the escrow to the worker, fee kept."""
    amount = Decimal(hire.escrow_amount or 0)
    fee = Decimal(hire.commission or 0)
    net = amount - fee if amount > fee else Decimal('0')
    worker = hire.skill.user

    if hire.payment_status == 'held' and amount > 0:
        release_escrow_commissioned(
            hire.client, worker, amount, fee, hire=hire,
            note=f'Work approved for order #{hire.id}',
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
    hire.report_review_note = ''
    hire.save()
    reviewer = f' by {by_user.username}' if by_user else ''
    _record_hire_event(
        hire, 'completed',
        f'Work approved{reviewer} — \u20a6{net} released to the worker (\u20a6{fee} platform fee kept).',
    )
    create_notification(
        worker, 'skill',
        f'\u20a6{net} released',
        f'Your work on order #{hire.id} ("{hire.item}") was approved. '
        f'\u20a6{net} was released to you (\u20a6{fee} platform fee).',
        icon='account_balance_wallet', color='#006e2f',
        action_url='/wallet/',
    )
    create_notification(
        hire.client, 'skill',
        f'Work approved: {hire.skill.title}',
        f'Our team reviewed and approved the work on order #{hire.id} ("{hire.item}"). '
        f'Payment was released to {worker.username}. Rate the work in your Orders.',
        icon='fact_check', color='#006e2f',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    return hire


def reject_hire_report(hire, note='', by_user=None):
    """Staff returned the report — send the order back to the worker."""
    hire.status = 'in_progress'
    hire.report_review_note = (note or 'The work report needs more detail. Please resubmit.')[:200]
    hire.save(update_fields=['status', 'report_review_note', 'updated_at'])
    _record_hire_event(
        hire, 'in_progress',
        f'Work report returned by platform review: {hire.report_review_note}',
    )
    create_notification(
        hire.skill.user, 'skill',
        f'Your report was returned: {hire.skill.title}',
        f'The report for order #{hire.id} ("{hire.item}") needs attention: '
        f'{hire.report_review_note}',
        icon='fact_check', color='#c2410c',
        action_url=f'/delivery/orders/{hire.id}/',
    )
    return hire
