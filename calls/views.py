import json

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from delivery.throttle import throttle

from .models import Call

User = get_user_model()


def _err(message, status=400):
    return JsonResponse({'ok': False, 'error': message}, status=status)


def _serialize(call, viewer):
    peer = call.callee if viewer == call.caller else call.caller
    return {
        'id': call.id,
        'status': call.status,
        'end_reason': call.end_reason,
        'offer': call.offer,
        'answer': call.answer,
        'ice_from_caller': call.ice_from_caller,
        'ice_from_callee': call.ice_from_callee,
        'answered_at': call.answered_at.isoformat() if call.answered_at else None,
        'started_at': call.started_at.isoformat(),
        'peer': {
            'id': peer.id,
            'username': peer.username,
            'verified': bool(getattr(peer.profile, 'email_verified', False)),
        },
    }


def _participant_call(request, call_id):
    call = get_object_or_404(Call, pk=call_id)
    if request.user not in (call.caller, call.callee):
        return None, _err('Not your call.', 403)
    return call, None


@login_required
@require_GET
def incoming_calls(request):
    if throttle(f'calls_incoming:{request.user.id}', limit=60, period=60):
        return JsonResponse({'ok': False, 'error': 'rate-limited'}, status=429)
    calls = Call.objects.filter(callee=request.user, status='ringing').order_by('-started_at')[:5]
    return JsonResponse({'ok': True, 'calls': [_serialize(c, request.user) for c in calls]})


@login_required
@require_POST
def start_call(request, callee_id):
    callee = get_object_or_404(User, pk=callee_id)
    if callee == request.user:
        return _err('You cannot call yourself.')
    existing = Call.objects.filter(
        caller=request.user, callee=callee, status='ringing'
    ).order_by('-started_at').first()
    if existing:
        return JsonResponse({'ok': True, 'call': _serialize(existing, request.user)})
    call = Call.objects.create(caller=request.user, callee=callee)
    return JsonResponse({'ok': True, 'call': _serialize(call, request.user)})


@login_required
@require_GET
def call_poll(request, call_id):
    if throttle(f'call_poll:{request.user.id}', limit=120, period=60):
        return JsonResponse({'ok': False, 'error': 'rate-limited'}, status=429)
    call, err = _participant_call(request, call_id)
    if err:
        return err
    return JsonResponse({'ok': True, 'call': _serialize(call, request.user)})


@login_required
@require_POST
def set_offer(request, call_id):
    call, err = _participant_call(request, call_id)
    if err:
        return err
    if request.user != call.caller:
        return _err('Only the caller sets the offer.', 403)
    call.offer = request.POST.get('sdp', '')
    call.save(update_fields=['offer'])
    return JsonResponse({'ok': True})


@login_required
@require_POST
def set_answer(request, call_id):
    call, err = _participant_call(request, call_id)
    if err:
        return err
    if request.user != call.callee:
        return _err('Only the callee answers.', 403)
    if call.status not in ('ringing', 'active'):
        return _err('This call is no longer ringing.', 409)
    call.answer = request.POST.get('sdp', '')
    call.status = 'active'
    call.answered_at = timezone.now()
    call.save(update_fields=['answer', 'status', 'answered_at'])
    return JsonResponse({'ok': True})


@login_required
@require_POST
def post_ice(request, call_id):
    call, err = _participant_call(request, call_id)
    if err:
        return err
    raw = request.POST.get('candidates', '')
    try:
        candidates = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        candidates = None
    if not isinstance(candidates, list):
        return _err('Invalid ICE payload.')
    field = 'ice_from_caller' if request.user == call.caller else 'ice_from_callee'
    current = getattr(call, field)
    current = current + candidates
    setattr(call, field, current)
    call.save(update_fields=[field])
    return JsonResponse({'ok': True})


@login_required
@require_POST
def end_call(request, call_id):
    call, err = _participant_call(request, call_id)
    if err:
        return err
    reason = request.POST.get('reason', '')
    if reason not in Call.END_REASONS:
        return _err('Invalid end reason.')
    if call.status in ('ended', 'missed', 'declined', 'cancelled', 'failed'):
        return JsonResponse({'ok': True, 'status': call.status})
    status_map = {
        'declined': 'declined',
        'missed': 'missed',
        'cancelled': 'cancelled',
        'error': 'failed',
    }
    call.status = status_map.get(reason, 'ended')
    call.end_reason = reason
    call.ended_at = timezone.now()
    call.save(update_fields=['status', 'end_reason', 'ended_at'])
    return JsonResponse({'ok': True, 'status': call.status})