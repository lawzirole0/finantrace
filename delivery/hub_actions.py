from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from dashboard.services.notifications import create_notification
from payments.models import UserPayoutAccount
from wallet.services import (
    WAITING_FEE,
    get_wallet,
    hold_from_wallet,
    refund_escrow,
    release_escrow_commissioned,
    charge_waiting_fee,
)
from accounts.states import STATE_CODES, area_in_state
from payments.services.flutterwave import (
    FlutterwaveError,
    dispatch_worker_payout,
    refund_payment,
)
from .disputes import notify_staff
from .helpers import (
    SKILL_CATEGORIES,
    _record_event,
    _record_hire_event,
    platform_commission_for,
)
from .models import (
    AccountReport,
    Delivery,
    HireRequest,
    SkillCall,
    SkillListing,
)


class _EscrowHoldFailed(Exception):
    """Raised when a wallet hold fails after the order row was created — rolls it back."""


def _flutterwave_refund(hire, note):
    """Refund a Flutterwave-paid order — gateway refund plus in-app ledger.

    Returns True on success; the caller should abort the action if False so a
    failed gateway refund never leaves a cancelled order in a broken state.
    """
    payment = hire.flutterwave_payments.filter(status='success').order_by('id').first()
    if not payment:
        return True
    try:
        return refund_payment(payment, note=note)
    except FlutterwaveError:
        return False


# ---------------------------------------------------------------------------
# Delivery actions
# ---------------------------------------------------------------------------

def _post_delivery(request, tab):
    """Client posts a new delivery listing to the Market."""
    item = request.POST.get('item_description', '').strip()
    pickup = request.POST.get('pickup_area', '').strip()
    dropoff = request.POST.get('dropoff_area', '').strip()
    pickup_address = request.POST.get('pickup_address', '').strip()
    dropoff_address = request.POST.get('dropoff_address', '').strip()
    pickup_state = request.POST.get('pickup_state', '')
    dropoff_state = request.POST.get('dropoff_state', '')
    if pickup_state not in STATE_CODES:
        pickup_state = ''
    if dropoff_state not in STATE_CODES:
        dropoff_state = ''
    if not item or not pickup or not dropoff:
        messages.error(request, 'Item, pickup area and dropoff area are required.')
    elif not pickup_state or not dropoff_state:
        messages.error(request, 'Pick the pickup and dropoff states.')
    elif not dropoff_address:
        messages.error(request, 'Add the dropoff doorstep address — street and house number.')
    elif not area_in_state(pickup_state, pickup):
        messages.error(request, 'Pick an area that belongs to the pickup state.')
    elif not area_in_state(dropoff_state, dropoff):
        messages.error(request, 'Pick an area that belongs to the dropoff state.')
    else:
        fee_raw = request.POST.get('fee', '').strip()
        try:
            fee = Decimal(fee_raw) if fee_raw else Decimal('0')
            valid_fee = fee >= 0
        except (InvalidOperation, TypeError, ValueError):
            fee = Decimal('0')
            valid_fee = False
        payment_method = request.POST.get('payment_method') or 'escrow'
        if payment_method not in ('escrow', 'bank_transfer'):
            payment_method = 'escrow'
        if not valid_fee:
            messages.error(request, 'Enter a valid delivery fee (\u20a6) \u2014 numbers only, e.g. 2000.')
        elif payment_method == 'escrow' and fee > 0 and get_wallet(request.user).balance < fee:
            messages.error(
                request,
                f'You need \u20a6{fee} in your wallet to post this delivery. Fund your wallet, or pick Bank Transfer to pay after the job. Then post again.',
            )
        else:
            try:
                with transaction.atomic():
                    delivery = Delivery.objects.create(
                        poster=request.user,
                        item_description=item,
                        pickup_area=pickup,
                        dropoff_area=dropoff,
                        pickup_state=pickup_state,
                        dropoff_state=dropoff_state,
                        pickup_address=request.POST.get('pickup_address', '').strip(),
                        dropoff_address=request.POST.get('dropoff_address', '').strip(),
                        fee=fee,
                        payment_method=payment_method,
                    )
                    if fee > 0 and payment_method == 'escrow':
                        delivery.escrow_amount = fee
                        delivery.commission = platform_commission_for(fee)
                        _, hold_ok = hold_from_wallet(
                            request.user, fee, delivery=delivery,
                            note=f'Escrow for delivery {delivery.tracking_number}',
                        )
                        if not hold_ok:
                            raise _EscrowHoldFailed
                        delivery.payment_status = 'held'
                        delivery.save(update_fields=['escrow_amount', 'commission', 'payment_status'])
                    elif fee > 0 and payment_method == 'bank_transfer':
                        delivery.escrow_amount = fee
                        delivery.commission = platform_commission_for(fee)
                        delivery.payment_status = 'none'
                        delivery.save(update_fields=['escrow_amount', 'commission', 'payment_status'])
            except _EscrowHoldFailed:
                messages.error(
                    request,
                    'Your wallet no longer has enough balance to hold the escrow. Fund it or pick Bank Transfer, then post again.',
                )
                return redirect(f"{reverse('delivery_hub')}?tab={tab}")
            _record_event(delivery, 'open', 'Delivery posted to the Market.')
            if fee > 0 and payment_method == 'escrow':
                messages.success(
                    request,
                    f'Delivery posted! An individual rider (bike or okada) will pick it up and bring it to your doorstep. '
                    f'Track it with code {delivery.tracking_number}. '
                    f'\u20a6{fee} is held in escrow: the rider receives \u20a6{fee - delivery.commission} and the platform keeps \u20a6{delivery.commission} on approval.',
                )
            elif fee > 0 and payment_method == 'bank_transfer':
                messages.success(
                    request,
                    f'Delivery posted! Track it with code {delivery.tracking_number}. You chose Bank Transfer '
                    f'\u2014 after the work is done, settle \u20a6{fee} by transfer and approve to mark it paid.',
                )
            else:
                messages.success(request, f'Delivery posted! An individual rider will pick it up and bring it to the doorstep. Track it with code {delivery.tracking_number}.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _pick_up(request, tab):
    """Rider claims an open delivery — race-condition safe with select_for_update."""
    raw_id = request.POST.get('delivery_id')
    try:
        did = int(raw_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            delivery = Delivery.objects.select_for_update().get(id=did)
            if delivery.poster == request.user:
                messages.error(request, 'You cannot pick up your own delivery.')
            elif delivery.status != 'open':
                messages.error(request, 'This delivery is no longer available.')
            else:
                delivery.rider = request.user
                delivery.status = 'picked_up'
                delivery.save()
                _record_event(delivery, 'picked_up', f'Picked up by {request.user.username}.')
                create_notification(
                    delivery.poster, 'delivery',
                    f'Delivery picked up: {delivery.tracking_number}',
                    f'{request.user.username} picked up "{delivery.item_description}". It is on the way to {delivery.dropoff_address or delivery.dropoff_area}.',
                    icon='local_shipping', color='#1e5af9',
                    action_url=f'/delivery/{delivery.tracking_number}/',
                )
                messages.success(request, f'Delivery {delivery.tracking_number} picked up! Bring it to the doorstep at {delivery.dropoff_address or delivery.dropoff_area}.')
    except Delivery.DoesNotExist:
        messages.error(request, 'Delivery not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _cancel_delivery(request, tab):
    """Poster cancels a delivery — refunds escrow if held."""
    raw_id = request.POST.get('delivery_id')
    try:
        did = int(raw_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            delivery = Delivery.objects.select_for_update().get(id=did)
            if delivery.poster != request.user:
                messages.error(request, 'Only the poster can cancel this delivery.')
            elif delivery.status not in ('open', 'picked_up'):
                messages.error(request, 'Only open or in-transit deliveries can be cancelled.')
            else:
                if delivery.payment_status == 'held':
                    refund_escrow(
                        delivery.poster, delivery.escrow_amount, delivery=delivery,
                        note=f'Refund for cancelled delivery {delivery.tracking_number}',
                    )
                    delivery.payment_status = 'refunded'
                    create_notification(
                        delivery.poster, 'delivery',
                        f'\u20a6{delivery.escrow_amount} refunded',
                        f'The escrow for delivery {delivery.tracking_number} was refunded to your wallet.',
                        icon='account_balance_wallet', color='#006e2f',
                        action_url='/wallet/',
                    )
                delivery.status = 'cancelled'
                delivery.save()
                _record_event(delivery, 'cancelled', f'Cancelled by {request.user.username}.')
                if delivery.rider and delivery.rider != delivery.poster:
                    create_notification(
                        delivery.rider, 'delivery',
                        f'Delivery cancelled: {delivery.tracking_number}',
                        f'"{delivery.item_description}" ({delivery.pickup_area} \u2192 {delivery.dropoff_area}) has been cancelled by the poster. Do not deliver this package.',
                        icon='local_shipping', color='#ba1a1a',
                        action_url=f'/delivery/{delivery.tracking_number}/',
                    )
                messages.success(request, 'Delivery cancelled.')
    except Delivery.DoesNotExist:
        messages.error(request, 'Delivery not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _mark_delivered(request, tab):
    """Rider marks a delivery as delivered — triggers approval if escrow is held."""
    raw_id = request.POST.get('delivery_id')
    try:
        did = int(raw_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            delivery = Delivery.objects.select_for_update().get(id=did)
            if delivery.rider != request.user:
                messages.error(request, 'Only the rider who picked it up can mark it delivered.')
            elif delivery.status != 'picked_up':
                messages.error(request, 'This delivery is not in progress.')
            elif (delivery.payment_method == 'escrow' and delivery.payment_status == 'held') or delivery.payment_method == 'bank_transfer':
                delivery.status = 'awaiting_approval'
                delivery.save(update_fields=['status', 'updated_at'])
                _record_event(delivery, 'awaiting_approval', f'Delivered by {request.user.username} \u2014 awaiting poster approval.')
                if delivery.payment_method == 'bank_transfer':
                    create_notification(
                        delivery.poster, 'delivery',
                        f'Confirm delivery: {delivery.tracking_number}',
                        f'{request.user.username} delivered "{delivery.item_description}" to your doorstep at {delivery.dropoff_address or delivery.dropoff_area}. Pay \u20a6{delivery.escrow_amount} by Bank Transfer, then approve to mark it paid.',
                        icon='local_shipping', color='#c2410c',
                        action_url=f'/delivery/{delivery.tracking_number}/',
                    )
                    messages.success(request, f'Delivery {delivery.tracking_number} marked delivered. Settle \u20a6{delivery.escrow_amount} by Bank Transfer \u2014 the poster will approve once it is paid.')
                else:
                    create_notification(
                        delivery.poster, 'delivery',
                        f'Confirm delivery: {delivery.tracking_number}',
                        f'{request.user.username} delivered "{delivery.item_description}" to your doorstep at {delivery.dropoff_address or delivery.dropoff_area}. Approve to release \u20a6{delivery.escrow_amount} to them.',
                        icon='local_shipping', color='#c2410c',
                        action_url=f'/delivery/{delivery.tracking_number}/',
                    )
                    messages.success(request, f'Delivery {delivery.tracking_number} marked delivered. The poster will approve to release your pay.')
            else:
                delivery.status = 'delivered'
                delivery.save(update_fields=['status', 'updated_at'])
                _record_event(delivery, 'delivered', f'Delivered by {request.user.username}.')
                create_notification(
                    delivery.poster, 'delivery',
                    f'Delivery delivered: {delivery.tracking_number}',
                    f'{request.user.username} delivered "{delivery.item_description}" to {delivery.dropoff_area}.',
                    icon='local_shipping', color='#006e2f',
                    action_url=f'/delivery/{delivery.tracking_number}/',
                )
                messages.success(request, f'Delivery {delivery.tracking_number} delivered!')
    except Delivery.DoesNotExist:
        messages.error(request, 'Delivery not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _delivery_approve(request, tab):
    """Poster approves a delivered order — releases escrow to rider."""
    raw_id = request.POST.get('delivery_id')
    try:
        did = int(raw_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            delivery = Delivery.objects.select_for_update().get(id=did)
            if delivery.poster != request.user:
                messages.error(request, 'Only the poster can approve this delivery.')
            elif delivery.status != 'awaiting_approval':
                messages.error(request, 'This delivery is not awaiting your approval.')
            else:
                if delivery.payment_method == 'escrow' and delivery.payment_status == 'held' and delivery.rider and delivery.rider != delivery.poster:
                    release_escrow_commissioned(
                        delivery.poster, delivery.rider, delivery.escrow_amount,
                        delivery.commission, delivery=delivery,
                        note=f'Delivery {delivery.tracking_number} approved',
                    )
                    delivery.payment_status = 'released'
                    create_notification(
                        delivery.rider, 'delivery',
                        f'\u20a6{delivery.escrow_amount - delivery.commission} paid out',
                        f'Your fee for delivery {delivery.tracking_number} was approved and paid to your wallet (\u20a6{delivery.commission} platform fee).',
                        icon='account_balance_wallet', color='#006e2f',
                        action_url='/wallet/',
                    )
                elif delivery.payment_method == 'bank_transfer' and delivery.payment_status != 'released':
                    delivery.payment_status = 'released'
                    if delivery.rider:
                        payout = getattr(delivery.rider, 'payout_account', None)
                        payout_note = (
                            f' It will be paid to your {payout.bank_name} account ({payout.account_number}).'
                            if payout else ' Add your OPay account in your wallet so your payout can be sent there.'
                        )
                        create_notification(
                            delivery.rider, 'delivery',
                            f'Delivery paid: {delivery.tracking_number}',
                            f'The poster marked delivery {delivery.tracking_number} as paid via Bank Transfer. You receive \u20a6{delivery.escrow_amount - delivery.commission} (\u20a6{delivery.commission} platform fee).{payout_note}',
                            icon='account_balance_wallet', color='#006e2f',
                            action_url=f'/delivery/{delivery.tracking_number}/',
                        )
                delivery.status = 'delivered'
                delivery.save()
                _record_event(delivery, 'delivered', f'Approved by {request.user.username} (poster).')
                if delivery.payment_method == 'bank_transfer':
                    messages.success(request, 'Delivery approved and marked as paid via Bank Transfer. Thank you!')
                else:
                    messages.success(request, 'Delivery approved. Thank you!')
    except Delivery.DoesNotExist:
        messages.error(request, 'Delivery not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _delivery_reject(request, tab):
    """Poster disputes a delivered order — freezes escrow for admin review.

    No money moves here. The delivery goes into the 'disputed' state with the
    escrow still held; an admin then decides whether to refund the poster
    (keeping the platform fee) or release payment to the rider.
    """
    raw_id = request.POST.get('delivery_id')
    reason = (request.POST.get('dispute_reason') or '').strip()
    evidence = (request.POST.get('dispute_evidence') or '').strip()
    try:
        did = int(raw_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            delivery = Delivery.objects.select_for_update().get(id=did)
            if delivery.poster != request.user:
                messages.error(request, 'Only the poster can dispute this delivery.')
            elif delivery.status != 'awaiting_approval':
                messages.error(request, 'This delivery is not awaiting your decision.')
            elif not reason:
                messages.error(request, 'Tell us what went wrong so we can review your dispute.')
            else:
                delivery.status = 'disputed'
                delivery.dispute_reason = reason[:2000]
                delivery.dispute_evidence = evidence[:2000]
                delivery.disputed_at = timezone.now()
                delivery.dispute_resolution = ''
                delivery.dispute_resolved_at = None
                delivery.save()
                _record_event(
                    delivery, 'disputed',
                    f'Dispute raised by {request.user.username} (poster): {reason[:150]}',
                )
                if delivery.rider:
                    create_notification(
                        delivery.rider, 'delivery',
                        f'Dispute raised: {delivery.tracking_number}',
                        f'The poster raised a dispute on delivery {delivery.tracking_number}. The money stays in escrow while our team reviews it. Reach out to sort it out.',
                        icon='gavel', color='#ba1a1a',
                        action_url=f'/delivery/{delivery.tracking_number}/',
                    )
                notify_staff(
                    f'Dispute raised on delivery {delivery.tracking_number}',
                    f'{request.user.username} disputed delivery {delivery.tracking_number} \u2014 reason: {reason[:300]}. Review it in the admin.',
                )
                messages.success(
                    request,
                    'Dispute raised. Your money stays safely in escrow while our team reviews it \u2014 we will update you shortly.',
                )
    except Delivery.DoesNotExist:
        messages.error(request, 'Delivery not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _track_delivery(request, tab):
    """Redirect to the delivery detail page by tracking number."""
    tracking = request.POST.get('tracking_number', '').strip()
    if not tracking:
        messages.error(request, 'Enter a tracking number.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        delivery = Delivery.objects.get(tracking_number=tracking.upper())
    except Delivery.DoesNotExist:
        messages.error(request, f'No delivery found with code {tracking.upper()}')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    return redirect('delivery_detail', tracking_number=tracking.upper())


# ---------------------------------------------------------------------------
# Skill actions
# ---------------------------------------------------------------------------

def _post_skill(request, tab):
    """Worker posts a new skill listing to the Market."""
    title = request.POST.get('title', '').strip()
    skill_area = request.POST.get('area', '').strip()
    category = request.POST.get('category', 'other')
    skill_state = request.POST.get('state', '')
    if skill_state not in STATE_CODES:
        skill_state = ''
    if not title or not skill_area:
        messages.error(request, 'A skill title and your area are required.')
    elif not skill_state:
        messages.error(request, 'Pick the state you work in.')
    elif not area_in_state(skill_state, skill_area):
        messages.error(request, 'Pick an area that belongs to the state you work in.')
    else:
        charge_raw = request.POST.get('charge', '').strip()
        try:
            skill_charge = Decimal(charge_raw) if charge_raw else None
            valid_charge = skill_charge is not None and skill_charge > 0
        except (InvalidOperation, TypeError, ValueError):
            skill_charge = None
            valid_charge = False
        if not valid_charge:
            messages.error(request, 'Set a fixed price (\u20a6) for your service.')
        else:
            SkillListing.objects.create(
                user=request.user,
                category=category if category in SKILL_CATEGORIES else 'other',
                title=title,
                area=skill_area,
                state=skill_state,
                description=request.POST.get('description', '').strip(),
                charge=skill_charge,
            )
            messages.success(request, 'Your skill is now listed in the Market!')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _toggle_skill(request, tab):
    """Toggle a skill listing between active and paused."""
    from django.shortcuts import get_object_or_404
    listing = get_object_or_404(SkillListing, id=request.POST.get('listing_id'), user=request.user)
    listing.is_active = not listing.is_active
    listing.save()
    state = 'live' if listing.is_active else 'paused'
    messages.success(request, f'Listing is now {state} in the Market.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _toggle_availability(request, tab):
    """Toggle the user's online availability for delivery pickups."""
    profile = request.user.profile
    profile.available_now = not profile.available_now
    profile.save()
    state = 'online and available' if profile.available_now else 'offline'
    messages.success(request, f'You are now {state} for delivery pickups.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _delete_skill(request, tab):
    """Delete a skill listing."""
    SkillListing.objects.filter(id=request.POST.get('listing_id'), user=request.user).delete()
    messages.success(request, 'Skill listing removed.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _edit_skill(request, tab):
    """Edit a skill listing's title, charge, description, or active status."""
    from django.shortcuts import get_object_or_404
    listing = get_object_or_404(SkillListing, id=request.POST.get('listing_id'), user=request.user)
    new_title = request.POST.get('title', '').strip()
    new_charge = request.POST.get('charge', '').strip()
    if new_title:
        listing.title = new_title
    if new_charge:
        try:
            charge = Decimal(new_charge)
            valid_charge = charge > 0
        except (InvalidOperation, TypeError, ValueError):
            charge = None
            valid_charge = False
        if not valid_charge:
            messages.error(request, 'Enter a valid price (\u20a6) \u2014 numbers only, e.g. 5000.')
            return redirect(f"{reverse('delivery_hub')}?tab={tab}")
        listing.charge = charge
    listing.description = request.POST.get('description', '').strip()
    if 'is_active' in request.POST:
        listing.is_active = request.POST.get('is_active') == 'on'
    listing.save()
    messages.success(request, 'Listing updated.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


# ---------------------------------------------------------------------------
# Skill call actions
# ---------------------------------------------------------------------------

def _skill_call_post(request, tab):
    """Client posts a new skill call to the board — notifies matching workers."""
    title = request.POST.get('title', '').strip()
    category = request.POST.get('category', 'other')
    details = request.POST.get('details', '').strip()
    call_state = request.POST.get('state', '')
    call_area = request.POST.get('area', '').strip()
    if call_state not in STATE_CODES:
        call_state = ''
    if not title:
        messages.error(request, 'Tell people what work you need done.')
    elif category not in SKILL_CATEGORIES:
        messages.error(request, 'Pick a skill category.')
    elif not call_state:
        messages.error(request, 'Pick the state where the work is needed.')
    else:
        budget_raw = request.POST.get('budget', '').strip()
        try:
            budget = Decimal(budget_raw) if budget_raw else None
            valid_budget = budget is None or budget >= 0
        except (InvalidOperation, TypeError, ValueError):
            budget = None
            valid_budget = False
        if not valid_budget:
            messages.error(request, 'Enter a valid budget (\u20a6) \u2014 numbers only, e.g. 5000.')
        else:
            call = SkillCall.objects.create(
                client=request.user,
                category=category,
                title=title,
                details=details,
                area=call_area,
                state=call_state,
                budget=budget,
                currency=request.user.profile.currency,
            )
            loc = _capture_client_location(request)
            if loc:
                call.client_lat, call.client_lng = loc
                call.client_location_at = timezone.now()
                call.save(update_fields=['client_lat', 'client_lng', 'client_location_at'])
            worker_ids = list(
                SkillListing.objects.filter(
                    is_active=True, category=category, state=call_state,
                ).exclude(user=request.user)
                .values_list('user_id', flat=True).distinct()[:50]
            )
            for worker in User.objects.filter(id__in=worker_ids):
                create_notification(
                    worker, 'skill',
                    f'New job near you: {title}',
                    f'{request.user.username} needs a {call.get_category_display()} in {call_area or call_state}. Claim it on the Skill Call board.',
                    icon='work', color='#0d9488',
                    action_url=f'/delivery/skill-calls/?state={call_state}',
                )
            messages.success(request, 'Job posted! Nearby workers with this skill will see it.')
    if call_state:
        return redirect(f"{reverse('skill_call_board')}?state={call_state}")
    return redirect('skill_call_board')


def _skill_call_claim(request, tab):
    """Worker claims a skill call — creates a HireRequest and holds escrow."""
    from .helpers import _haversine_km
    raw_call_id = request.POST.get('call_id')
    listing_id = request.POST.get('listing_id', '')
    try:
        cid = int(raw_call_id)
    except (TypeError, ValueError):
        return redirect('skill_call_board')
    with transaction.atomic():
        call = SkillCall.objects.select_for_update().get(id=cid)
        if call.status != 'open':
            messages.error(request, 'This job call is no longer open.')
        elif call.client == request.user:
            messages.error(request, 'You cannot claim your own job call.')
        else:
            listing = SkillListing.objects.filter(
                id=listing_id, user=request.user, is_active=True,
            ).first()
            if listing is None:
                messages.error(request, 'Pick one of your own active listings to claim with.')
            elif listing.category != call.category:
                messages.error(request, 'That listing is a different skill from the job call.')
            elif call.budget is None and not listing.charge:
                messages.error(request, 'This job has no budget and your listing has no price. Set a price on your listing first.')
            else:
                amount = call.budget or listing.charge or Decimal('0')
                call.status = 'accepted'
                call.claimed_by = request.user
                call.listing = listing
                call.updated_at = timezone.now()
                call.save(update_fields=['status', 'claimed_by', 'listing', 'updated_at'])
                hire = HireRequest.objects.create(
                    skill=listing,
                    skill_call=call,
                    client=call.client,
                    item=call.title,
                    details=call.details,
                    where=call.area,
                    state=call.state,
                    budget=call.budget,
                    currency=call.currency,
                    payment_method='escrow',
                )
                if amount > 0:
                    hire.escrow_amount = amount
                    hire.commission = platform_commission_for(amount)
                    _, ok = hold_from_wallet(
                        call.client, amount, hire=hire,
                        note=f'Escrow for skill call #{call.id}',
                    )
                    hire.payment_status = 'held' if ok else 'none'
                    hire.save(update_fields=['escrow_amount', 'commission', 'payment_status'])
                    if not ok:
                        call.status = 'open'
                        call.claimed_by = None
                        call.listing = None
                        call.hire = None
                        call.save(update_fields=['status', 'claimed_by', 'listing', 'hire'])
                        hire.delete()
                        messages.error(request, 'The client\'s wallet doesn\'t have enough funds for this job. Ask them to top up, then try again.')
                        return redirect('skill_call_board')
                if call.client_lat is not None and call.client_lng is not None:
                    hire.client_share_location = True
                    hire.client_last_lat = call.client_lat
                    hire.client_last_lng = call.client_lng
                    hire.client_last_location_at = call.client_location_at
                    hire.save(update_fields=[
                        'client_share_location', 'client_last_lat',
                        'client_last_lng', 'client_last_location_at',
                    ])
                call.hire = hire
                call.save(update_fields=['hire'])
                _record_hire_event(hire, 'requested', f'Claimed by {request.user.username} from skill call #{call.id}.')
                create_notification(
                    call.client, 'skill',
                    f'Job claimed: {call.title}',
                    f'{request.user.username} ({listing.title}) claimed your job. {"₦" + str(amount) + " is held in escrow." if amount else "Confirm the work details with them."}',
                    icon='handshake', color='#0d9488',
                    action_url=f'/delivery/orders/{hire.id}/',
                )
                messages.success(request, f'Job claimed! Order sent to {call.client.username}.')
    return redirect('skill_call_board')


def _skill_call_cancel(request, tab):
    """Client cancels an open skill call."""
    from django.shortcuts import get_object_or_404
    call = get_object_or_404(SkillCall, id=request.POST.get('call_id'), client=request.user)
    if call.status != 'open':
        messages.error(request, 'Only open job calls can be cancelled.')
    else:
        call.status = 'cancelled'
        call.save(update_fields=['status'])
        messages.success(request, 'Job call cancelled.')
    return redirect('skill_call_board')


# ---------------------------------------------------------------------------
# Hire / order actions
# ---------------------------------------------------------------------------

def _capture_client_location(request):
    """Read the client's GPS (lat/lng) from the form and validate it.

    Returns (lat, lng) as Decimal when both are present and valid, else None.
    """
    lat_raw = request.POST.get('client_lat', '').strip()
    lng_raw = request.POST.get('client_lng', '').strip()
    if not lat_raw or not lng_raw:
        return None
    try:
        lat = Decimal(lat_raw)
        lng = Decimal(lng_raw)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
        return None
    return lat, lng


def _apply_client_location(instance, loc):
    """Enable client location sharing on a hire/call and store the last GPS fix."""
    if not loc:
        return
    lat, lng = loc
    instance.client_share_location = True
    instance.client_last_lat = lat
    instance.client_last_lng = lng
    instance.client_last_location_at = timezone.now()
    instance.save(update_fields=[
        'client_share_location', 'client_last_lat',
        'client_last_lng', 'client_last_location_at',
    ])

def _hire(request, tab):
    """Client directly hires a worker — creates a HireRequest and holds escrow."""
    from django.shortcuts import get_object_or_404
    listing = get_object_or_404(SkillListing, id=request.POST.get('listing_id'))
    item = request.POST.get('item', '').strip()
    if listing.user == request.user:
        messages.error(request, 'You cannot hire yourself.')
    elif not listing.is_active:
        messages.error(request, 'This listing is no longer available.')
    elif not item:
        messages.error(request, 'Tell the worker what you need.')
    else:
        quantity_raw = request.POST.get('quantity', '1').strip()
        try:
            quantity = max(1, int(quantity_raw))
        except (TypeError, ValueError):
            quantity = 1
        budget_raw = request.POST.get('budget', '').strip()
        try:
            budget = Decimal(budget_raw) if budget_raw else None
            valid_budget = budget is None or budget >= 0
        except (InvalidOperation, TypeError, ValueError):
            budget = None
            valid_budget = False
        if not valid_budget:
            messages.error(request, 'Enter a valid budget (\u20a6) \u2014 numbers only, e.g. 5000.')
        else:
            charge = listing.charge or Decimal('0')
            payment_method = (request.POST.get('payment_method') or 'escrow').strip()
            if payment_method not in ('escrow', 'bank_transfer', 'flutterwave'):
                payment_method = 'escrow'
            if charge > 0 and payment_method == 'escrow' and get_wallet(request.user).balance < charge:
                messages.error(
                    request,
                    f'You need \u20a6{charge} in your wallet to place this order with escrow. Fund your wallet, or pick Bank Transfer or Flutterwave to pay after the work is done.',
                )
            else:
                interaction = request.POST.get('when_needed', '').strip()
                when_needed = None
                if interaction:
                    try:
                        when_needed = timezone.datetime.strptime(interaction, '%Y-%m-%d').date()
                    except ValueError:
                        when_needed = None
                is_gift = request.POST.get('is_gift') in ('1', 'on', 'true', 'yes')
                recipient_name = request.POST.get('recipient_name', '').strip()
                recipient_phone = request.POST.get('recipient_phone', '').strip()
                recipient_relation = request.POST.get('recipient_relation', '').strip()
                recipient_address = request.POST.get('recipient_address', '').strip()
                try:
                    with transaction.atomic():
                        hire = HireRequest.objects.create(
                            skill=listing,
                            client=request.user,
                            item=item,
                            details=request.POST.get('details', '').strip(),
                            quantity=quantity,
                            when_needed=when_needed,
                            where=request.POST.get('where', '').strip(),
                            state=request.POST.get('state', '') or listing.state or '',
                            budget=budget,
                            payment_method=payment_method,
                            recipient_name=recipient_name,
                            recipient_phone=recipient_phone,
                            recipient_relation=recipient_relation,
                            recipient_address=recipient_address,
                        )
                        if charge > 0 and payment_method == 'escrow':
                            hire.escrow_amount = charge
                            hire.commission = platform_commission_for(charge)
                            _, hold_ok = hold_from_wallet(
                                request.user, charge, hire=hire,
                                note=f'Escrow for order #{hire.id}',
                            )
                            if not hold_ok:
                                raise _EscrowHoldFailed
                            hire.payment_status = 'held'
                            hire.save(update_fields=['escrow_amount', 'commission', 'payment_status'])
                        elif charge > 0 and payment_method in ('bank_transfer', 'flutterwave'):
                            hire.escrow_amount = charge
                            hire.commission = platform_commission_for(charge)
                            hire.payment_status = 'none'
                            hire.save(update_fields=['escrow_amount', 'commission', 'payment_status'])
                        if not is_gift:
                            _apply_client_location(hire, _capture_client_location(request))
                except _EscrowHoldFailed:
                    messages.error(
                        request,
                        'Your wallet no longer has enough balance to hold the escrow. Fund it or pick Bank Transfer, then order again.',
                    )
                    return redirect(f"{reverse('delivery_hub')}?tab={tab}")
                _record_hire_event(hire, 'requested', f'Order placed by {request.user.username}.')
                request.session['last_order_id'] = hire.id
                order_url = f'/delivery/orders/{hire.id}/'
                if charge > 0 and payment_method == 'escrow':
                    create_notification(
                        listing.user, 'skill',
                        f'New order for "{listing.title}"',
                        f'{request.user.username} ordered: {item}. \u20a6{charge} is already in escrow \u2014 open it to confirm.',
                        icon='handshake', color='#1e5af9',
                        action_url=order_url,
                    )
                    messages.success(
                        request,
                        f'Order sent to {listing.user.username}! \u20a6{charge} is held in escrow and will be paid out when the work is completed.',
                    )
                elif charge > 0 and payment_method == 'flutterwave':
                    recipient_prompt = ''
                    if recipient_name:
                        recipient_prompt = f' It is for {recipient_name}' + (f' ({recipient_relation})' if recipient_relation else '') + '.'
                    create_notification(
                        listing.user, 'skill',
                        f'New order for "{listing.title}"',
                        f'{request.user.username} ordered: {item}.{recipient_prompt} They are paying by Flutterwave.',
                        icon='handshake', color='#1e5af9',
                        action_url=order_url,
                    )
                    hire.payment_status = 'none'
                    hire.save(update_fields=['payment_status', 'updated_at'])
                    messages.success(
                        request,
                        f'Order sent to {listing.user.username}! Now pay \u20a6{charge} with Flutterwave to hold it in escrow.',
                    )
                    return redirect(reverse('flutterwave_pay', args=[hire.id]))
                elif charge > 0 and payment_method == 'bank_transfer':
                    create_notification(
                        listing.user, 'skill',
                        f'New order for "{listing.title}"',
                        f'{request.user.username} ordered: {item}. The client chose Bank Transfer \u2014 after the work, they settle by transfer.',
                        icon='handshake', color='#1e5af9',
                        action_url=order_url,
                    )
                    messages.success(
                        request,
                        f'Order sent to {listing.user.username}! You chose Bank Transfer \u2014 after the work is done, settle \u20a6{charge} by transfer and approve to mark it paid.',
                    )
                else:
                    create_notification(
                        listing.user, 'skill',
                        f'New order for "{listing.title}"',
                        f'{request.user.username} ordered: {item}. Open it to confirm.',
                        icon='handshake', color='#1e5af9',
                        action_url=order_url,
                    )
                    messages.success(request, f'Order sent to {listing.user.username}!')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_accept(request, tab):
    """Worker accepts a hire request."""
    from django.shortcuts import get_object_or_404
    raw_hid = request.POST.get('hire_id')
    try:
        hid = int(raw_hid)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid request. Please try again.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")
    try:
        with transaction.atomic():
            hire = HireRequest.objects.select_for_update().get(id=hid, skill__user=request.user)
            if hire.status != 'requested':
                messages.error(request, 'This order is not awaiting your confirmation.')
            else:
                hire.status = 'accepted'
                hire.save()
                _record_hire_event(hire, 'accepted', f'Accepted by {request.user.username}.')
                create_notification(
                    hire.client, 'skill',
                    f'Order accepted: {hire.skill.title}',
                    f'{request.user.username} accepted your order: "{hire.item}". Start work when they confirm progress.',
                    icon='handshake', color='#006e2f',
                    action_url=f'/delivery/orders/{hire.id}/',
                )
                messages.success(request, 'Order accepted. Start work when you begin.')
    except HireRequest.DoesNotExist:
        messages.error(request, 'Order not found.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_start(request, tab):
    """Worker starts work on an accepted order."""
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), skill__user=request.user)
    if hire.status != 'accepted':
        messages.error(request, 'Only accepted orders can be started.')
    else:
        hire.status = 'in_progress'
        hire.save()
        _record_hire_event(hire, 'in_progress', f'Work started by {request.user.username}.')
        create_notification(
            hire.client, 'skill',
            f'Work in progress: {hire.skill.title}',
            f'{request.user.username} has started your order: "{hire.item}". Track progress in your Orders.',
            icon='handshake', color='#c2410c',
            action_url=f'/delivery/orders/{hire.id}/',
        )
        messages.success(request, 'Work started. Mark it completed when the job is done.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_eta(request, tab):
    """Worker sets or clears the arrival time estimate for an order."""
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), skill__user=request.user)
    if hire.status not in ('accepted', 'in_progress'):
        messages.error(request, 'Arrival time can only be set on an active order.')
    else:
        eta_raw = request.POST.get('eta_minutes', '').strip()
        if not eta_raw or eta_raw == 'clear':
            hire.eta_minutes = None
            hire.eta_set_at = None
            hire.save(update_fields=['eta_minutes', 'eta_set_at', 'updated_at'])
            messages.success(request, 'Arrival time cleared.')
        else:
            try:
                eta = int(eta_raw)
            except (TypeError, ValueError):
                eta = None
            if eta is None or not (5 <= eta <= 720):
                messages.error(request, 'Enter a valid arrival time between 5 and 720 minutes from now.')
            else:
                hire.eta_minutes = eta
                hire.eta_set_at = timezone.now()
                hire.save(update_fields=['eta_minutes', 'eta_set_at', 'updated_at'])
                create_notification(
                    hire.client, 'skill',
                    f'On the way: {hire.skill.title}',
                    f'{request.user.username} expects to arrive in about {eta} minutes.',
                    icon='near_me', color='#006e2f',
                    action_url=f'/delivery/orders/{hire.id}/',
                )
                messages.success(request, f'Arrival time set \u2014 the client will see about {eta} minutes.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_complete(request, tab):
    """Worker submits a written work report — automated review, then staff approval."""
    from django.shortcuts import get_object_or_404
    from .reviews import submit_hire_report
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), skill__user=request.user)
    report = (request.POST.get('work_report') or '').strip()
    if hire.status not in ('accepted', 'in_progress'):
        messages.error(request, 'Only started or accepted orders can be submitted for review.')
    elif hire.payment_method == 'flutterwave' and hire.payment_status != 'held':
        messages.error(request, 'The client has not paid for this order yet. Ask them to pay with Flutterwave first.')
    else:
        ok, reason = submit_hire_report(hire, report)
        if not ok:
            hire.report_review_note = reason[:200]
            hire.save(update_fields=['report_review_note', 'updated_at'])
            messages.error(request, f'Report not accepted: {reason}')
        else:
            messages.success(
                request,
                'Work report submitted. Our team will review the work before your payment is released.',
            )
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_approve(request, tab):
    """Client approves a completed order — releases escrow to worker."""
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), client=request.user)
    if hire.status != 'awaiting_approval':
        messages.error(request, 'This order is not awaiting your approval.')
    else:
        if hire.payment_method in ('escrow', 'flutterwave') and hire.payment_status == 'held':
            release_escrow_commissioned(
                hire.client, hire.skill.user, hire.escrow_amount,
                hire.commission, hire=hire,
                note=f'Order #{hire.id} approved',
            )
            hire.payment_status = 'released'
            payout_note = ''
            if hire.payment_method == 'flutterwave':
                try:
                    _, transfer_status = dispatch_worker_payout(hire)
                    if transfer_status == 'failed':
                        payout_note = ' (the bank payout is pending — see your wallet to fix your payout details)'
                except FlutterwaveError:
                    payout_note = ' (the bank payout could not be sent right now — we will retry)'
            create_notification(
                hire.skill.user, 'skill',
                f'\u20a6{hire.escrow_amount - hire.commission} paid out',
                f'Your payment for order #{hire.id} ("{hire.item}") was approved and released to your wallet (\u20a6{hire.commission} platform fee).{payout_note}',
                icon='account_balance_wallet', color='#006e2f',
                action_url='/wallet/',
            )
        elif hire.payment_method == 'bank_transfer' and hire.payment_status != 'released':
            hire.payment_status = 'released'
            payout = getattr(hire.skill.user, 'payout_account', None)
            payout_note = (
                f' It will be paid to your {payout.bank_name} account ({payout.account_number}).'
                if payout else ' Add your OPay account in your wallet so your payout can be sent there.'
            )
            create_notification(
                hire.skill.user, 'skill',
                f'Order paid: {hire.skill.title}',
                f'{hire.client.username} marked order #{hire.id} ("{hire.item}") as paid via Bank Transfer. You receive \u20a6{hire.escrow_amount - hire.commission} (\u20a6{hire.commission} platform fee).{payout_note}',
                icon='account_balance_wallet', color='#006e2f',
                action_url=f'/delivery/orders/{hire.id}/',
            )
        hire.status = 'completed'
        hire.save()
        _record_hire_event(hire, 'completed', f'Approved by {request.user.username} (client).')
        create_notification(
            hire.skill.user, 'skill',
            f'Order approved: {hire.skill.title}',
            f'{hire.client.username} approved your work: "{hire.item}".',
            icon='handshake', color='#006e2f',
            action_url=f'/delivery/orders/{hire.id}/',
        )
        if hire.payment_method == 'bank_transfer':
            messages.success(request, 'Order approved and marked as paid via Bank Transfer. Thank you!')
        else:
            messages.success(request, 'Order approved. Thank you!')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_reject_work(request, tab):
    """Client disputes completed work — freezes escrow for admin review.

    No money moves here. The order goes into the 'disputed' state with the
    escrow still held; an admin then decides whether to refund the client
    (keeping the platform fee) or release payment to the worker.
    """
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), client=request.user)
    reason = (request.POST.get('dispute_reason') or '').strip()
    evidence = (request.POST.get('dispute_evidence') or '').strip()
    if hire.status not in ('under_review', 'awaiting_approval'):
        messages.error(request, 'This order is not awaiting your decision.')
    elif not reason:
        messages.error(request, 'Tell us what went wrong so we can review your dispute.')
    else:
        hire.status = 'disputed'
        hire.dispute_reason = reason[:2000]
        hire.dispute_evidence = evidence[:2000]
        hire.disputed_at = timezone.now()
        hire.dispute_resolution = ''
        hire.dispute_resolved_at = None
        hire.save()
        _record_hire_event(
            hire, 'disputed',
            f'Dispute raised by {request.user.username} (client): {reason[:150]}',
        )
        create_notification(
            hire.skill.user, 'skill',
            f'Dispute raised: {hire.skill.title}',
            f'{hire.client.username} raised a dispute on order #{hire.id} ("{hire.item}"). The money stays in escrow while our team reviews it. Reach out to sort it out.',
            icon='gavel', color='#ba1a1a',
            action_url=f'/delivery/orders/{hire.id}/',
        )
        notify_staff(
            f'Dispute raised on order #{hire.id}',
            f'{request.user.username} disputed "{hire.item}" (order #{hire.id}) \u2014 reason: {reason[:300]}. Review it in the admin.',
        )
        messages.success(
            request,
            'Dispute raised. Your money stays safely in escrow while our team reviews it \u2014 we will update you shortly.',
        )
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_decline(request, tab):
    """Worker declines a hire request — refunds escrow if held."""
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), skill__user=request.user)
    if hire.status != 'requested':
        messages.error(request, 'This order is no longer awaiting your response.')
    else:
        if hire.payment_status == 'held' and hire.payment_method == 'flutterwave':
            if not _flutterwave_refund(hire, f'Refund for declined order #{hire.id}'):
                messages.error(request, 'The payment refund could not be processed by the bank right now. Please try again in a moment.')
                return redirect(f"{reverse('delivery_hub')}?tab={tab}")
            hire.payment_status = 'refunded'
            create_notification(
                hire.client, 'skill',
                f'\u20a6{hire.escrow_amount} refunded',
                f'The escrow for order #{hire.id} ("{hire.item}") was refunded to you via Flutterwave.',
                icon='account_balance_wallet', color='#006e2f',
                action_url='/wallet/',
            )
        elif hire.payment_status == 'held':
            refund_escrow(
                hire.client, hire.escrow_amount, hire=hire,
                note=f'Refund for declined order #{hire.id}',
            )
            hire.payment_status = 'refunded'
            create_notification(
                hire.client, 'skill',
                f'\u20a6{hire.escrow_amount} refunded',
                f'The escrow for order #{hire.id} ("{hire.item}") was refunded to your wallet.',
                icon='account_balance_wallet', color='#006e2f',
                action_url='/wallet/',
            )
        hire.status = 'declined'
        hire.save()
        _record_hire_event(hire, 'declined', f'Declined by {request.user.username}.')
        create_notification(
            hire.client, 'skill',
            f'Order declined: {hire.skill.title}',
            f'{request.user.username} could not take your order "{hire.item}". Try another worker in the Market.',
            icon='handshake', color='#c2410c',
            action_url='/delivery/',
        )
        messages.success(request, 'Order declined. The customer has been notified.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _order_cancel(request, tab):
    """Client cancels an order.

    Before any work starts (requested/accepted) the escrow is refunded
    immediately. Once work is in progress, cancelling freezes the escrow in the
    'disputed' state for admin review so a worker is not left unpaid.
    """
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), client=request.user)
    if hire.status not in ('requested', 'accepted', 'in_progress'):
        messages.error(request, 'This order cannot be cancelled right now.')
    elif hire.status == 'in_progress':
        hire.status = 'disputed'
        hire.dispute_reason = (
            request.POST.get('dispute_reason') or 'Client cancelled the order while work was in progress.'
        ).strip()[:2000]
        hire.disputed_at = timezone.now()
        hire.dispute_resolution = ''
        hire.dispute_resolved_at = None
        hire.save()
        _record_hire_event(hire, 'disputed', f'Cancellation disputed by {request.user.username} (client) \u2014 work already in progress.')
        create_notification(
            hire.skill.user, 'skill',
            f'Dispute raised: {hire.skill.title}',
            f'{request.user.username} tried to cancel order #{hire.id} ("{hire.item}") after work started. The money stays in escrow while our team reviews it.',
            icon='gavel', color='#ba1a1a',
            action_url=f'/delivery/orders/{hire.id}/',
        )
        notify_staff(
            f'Cancellation disputed on order #{hire.id}',
            f'{request.user.username} cancelled "{hire.item}" (order #{hire.id}) after work was in progress. Review it in the admin.',
        )
        messages.success(
            request,
            'Cancellation noted. Because the work was already in progress, the money stays in escrow while our team reviews it.',
        )
    else:
        if hire.payment_status == 'held' and hire.payment_method == 'flutterwave':
            if not _flutterwave_refund(hire, f'Refund for cancelled order #{hire.id}'):
                messages.error(request, 'The payment refund could not be processed by the bank right now. Please try again in a moment.')
                return redirect(f"{reverse('delivery_hub')}?tab={tab}")
            hire.payment_status = 'refunded'
        elif hire.payment_status == 'held':
            refund_escrow(
                hire.client, hire.escrow_amount, hire=hire,
                note=f'Refund for cancelled order #{hire.id}',
            )
            hire.payment_status = 'refunded'
        hire.status = 'cancelled'
        hire.save()
        _record_hire_event(hire, 'cancelled', f'Cancelled by {request.user.username} (client).')
        create_notification(
            hire.skill.user, 'skill',
            f'Order cancelled: {hire.skill.title}',
            f'{request.user.username} cancelled their order: "{hire.item}". Stop work on it.',
            icon='handshake', color='#ba1a1a',
            action_url='/delivery/orders/',
        )
        messages.success(request, 'Order cancelled. The worker has been notified.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


# ---------------------------------------------------------------------------
# Rating actions
# ---------------------------------------------------------------------------

def _rate_rider(request, tab):
    """Poster rates a delivery rider (1-5 stars)."""
    from django.shortcuts import get_object_or_404
    delivery = get_object_or_404(Delivery, id=request.POST.get('delivery_id'))
    stars = request.POST.get('stars', '')
    try:
        stars = int(stars)
        valid = 1 <= stars <= 5
    except (TypeError, ValueError):
        valid = False
    if delivery.status != 'delivered':
        messages.error(request, 'You can only rate a delivered delivery.')
    elif delivery.poster != request.user:
        messages.error(request, 'Only the poster can rate this delivery.')
    elif not delivery.rider or delivery.rider == request.user:
        messages.error(request, 'You cannot rate yourself.')
    elif not valid:
        messages.error(request, 'Pick a rating from 1 to 5 stars.')
    elif hasattr(delivery, 'rating'):
        messages.error(request, 'You already rated this delivery.')
    else:
        from .models import DeliveryRating
        DeliveryRating.objects.create(
            delivery=delivery, rater=request.user,
            rider=delivery.rider, stars=stars,
        )
        create_notification(
            delivery.rider, 'delivery',
            f'You got a {stars}\u2605 rating',
            f'{request.user.username} rated your delivery {delivery.tracking_number}.',
            icon='star', color='#c2410c',
            action_url='/delivery/',
        )
        messages.success(request, f'Thanks! You rated the rider {stars}\u2605.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


def _rate_worker(request, tab):
    """Client rates a skill worker (1-5 stars)."""
    from django.shortcuts import get_object_or_404
    hire = get_object_or_404(HireRequest, id=request.POST.get('hire_id'), client=request.user)
    stars = request.POST.get('stars', '')
    try:
        stars = int(stars)
        valid = 1 <= stars <= 5
    except (TypeError, ValueError):
        valid = False
    if hire.status != 'completed':
        messages.error(request, 'You can only rate a completed job.')
    elif hire.client != request.user:
        messages.error(request, 'Only the client can rate this job.')
    elif not valid:
        messages.error(request, 'Pick a rating from 1 to 5 stars.')
    elif hasattr(hire, 'rating'):
        messages.error(request, 'You already rated this job.')
    else:
        from .models import SkillRating
        SkillRating.objects.create(
            hire_request=hire, client=request.user,
            worker=hire.skill.user, stars=stars,
        )
        create_notification(
            hire.skill.user, 'skill',
            f'You got a {stars}\u2605 rating',
            f'{request.user.username} rated your service "{hire.skill.title}".',
            icon='star', color='#c2410c',
            action_url='/delivery/',
        )
        messages.success(request, f'Thanks! You rated {hire.skill.user.username} {stars}\u2605.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")


# ---------------------------------------------------------------------------
# Moderation / Report
# ---------------------------------------------------------------------------

def _report_user(request, tab):
    target_id = request.POST.get('target_id')
    reason = request.POST.get('report_reason', 'other')
    note = request.POST.get('report_note', '').strip()
    delivery_id = request.POST.get('report_delivery_id')
    hire_id = request.POST.get('report_hire_id')
    skill_listing_id = request.POST.get('report_skill_listing_id')
    skill_call_id = request.POST.get('report_skill_call_id')

    if not target_id:
        messages.error(request, 'Report failed — missing user.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")

    try:
        target = User.objects.get(pk=target_id)
    except User.DoesNotExist:
        messages.error(request, 'Report failed — user not found.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")

    if target == request.user:
        messages.error(request, 'You cannot report yourself.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")

    # Prevent duplicate open report on the same target by same reporter
    if AccountReport.objects.filter(
        reporter=request.user, target_user=target, status='open'
    ).exists():
        messages.warning(request, 'You already have an open report against this user.')
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")

    report = AccountReport.objects.create(
        reporter=request.user,
        target_user=target,
        reason=reason,
        note=note,
        delivery_id=delivery_id or None,
        hire_id=hire_id or None,
        skill_listing_id=skill_listing_id or None,
        skill_call_id=skill_call_id or None,
    )
    messages.success(request, f'Report submitted — our team will review it. Thank you for helping keep finanTrace safe.')
    return redirect(f"{reverse('delivery_hub')}?tab={tab}")
# ---------------------------------------------------------------------------

HANDLERS = {
    'post_delivery': _post_delivery,
    'pick_up': _pick_up,
    'cancel': _cancel_delivery,
    'mark_delivered': _mark_delivered,
    'delivery_approve': _delivery_approve,
    'delivery_reject': _delivery_reject,
    'track': _track_delivery,
    'post_skill': _post_skill,
    'toggle_skill': _toggle_skill,
    'toggle_availability': _toggle_availability,
    'delete_skill': _delete_skill,
    'edit_skill': _edit_skill,
    'skill_call_post': _skill_call_post,
    'skill_call_claim': _skill_call_claim,
    'skill_call_cancel': _skill_call_cancel,
    'hire': _hire,
    'order_accept': _order_accept,
    'order_start': _order_start,
    'order_eta': _order_eta,
    'order_complete': _order_complete,
    'order_approve': _order_approve,
    'order_reject_work': _order_reject_work,
    'order_decline': _order_decline,
    'order_cancel': _order_cancel,
    'rate_rider': _rate_rider,
    'rate_worker': _rate_worker,
    'report': _report_user,
}
