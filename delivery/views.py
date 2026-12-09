from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.currencies import CURRENCY_CHOICES
from accounts.models import UserProfile
from accounts.states import (
    NIGERIAN_STATES, STATE_AREAS, STATE_CODES,
    area_in_state, areas_for_state, minimum_wage_for, state_coords,
)
from .throttle import throttle
from .models import (
    Delivery,
    DeliveryRating,
    HireLocationPing,
    HireRequest,
    SkillCall,
    SkillListing,
    SkillRating,
)
from .helpers import (
    SKILL_CATEGORIES,
    _areas,
    _fmt,
    _haversine_km,
    _nearby_people,
    _nearest_state,
    _people_map_items,
    _people_near_aggregates,
    _profile_coords,
    _rating_rows,
    _states,
    _whatsapp_url,
)
from .feed import _feed, _map_items
from .hub_actions import HANDLERS
from .onboarding import get_onboarding


def _is_suspended(user):
    """Return True if user is currently suspended (auto-unsuspend on expiry)."""
    from django.utils import timezone
    prof = user.profile
    if not prof.is_suspended:
        return False
    if prof.suspended_until and prof.suspended_until <= timezone.now():
        prof.is_suspended = False
        prof.suspended_until = None
        prof.suspended_reason = ''
        prof.save(update_fields=['is_suspended', 'suspended_until', 'suspended_reason'])
        return False
    return True


def _geo_point(request):
    """Resolve the anchor lat/lng for "near me" views.

    Uses the device fix from ?lat=&lng=&near=1 when present and valid,
    otherwise falls back to the user's saved profile coordinates.
    Returns (lat, lng, geo) where geo is True when device coords are in play.
    """
    geo = request.GET.get('near') == '1'
    la = lo = None
    if geo:
        try:
            la = float(request.GET.get('lat', '').strip())
            lo = float(request.GET.get('lng', '').strip())
            if not (-90 <= la <= 90 and -180 <= lo <= 180):
                la = lo = None
        except (TypeError, ValueError):
            la = lo = None
    if la is None or lo is None:
        profile = request.user.profile
        if profile.latitude is not None and profile.longitude is not None:
            la = float(profile.latitude)
            lo = float(profile.longitude)
        return la, lo, False
    return la, lo, True


def _shortcut_ajax_response(request):
    """After an AJAX POST to a hub handler, return a JSON summary so the page
    can update in place instead of reloading."""
    msgs = list(messages.get_messages(request))
    order_id = request.session.pop('last_order_id', None)
    ok = False
    text = ''
    for m in msgs:
        if m.level in (messages.SUCCESS, messages.INFO):
            ok = True
            text = str(m.message)
        else:
            text = str(m.message)
    return JsonResponse({
        'ok': ok,
        'message': text,
        'order_id': order_id,
        'version': '1',
    })


@login_required
def delivery_hub(request):
    """Main hub — handles POST actions via a dispatch table, renders the browse/post/activity tabs."""
    area = request.GET.get('area', '').strip()
    state = request.GET.get('state', '').strip()
    if state not in STATE_CODES:
        state = ''
    geo = False
    geo_lat = request.GET.get('lat', '').strip()
    geo_lng = request.GET.get('lng', '').strip()
    if geo_lat and geo_lng:
        try:
            near_state = _nearest_state(float(geo_lat), float(geo_lng))
        except (TypeError, ValueError):
            near_state = ''
        if near_state in STATE_CODES:
            state = near_state
            area = ''
            geo = True
    selected_filter = request.GET.get('filter', 'all')
    if selected_filter not in ('all',) + tuple(SKILL_CATEGORIES):
        selected_filter = 'all'
    nearby = request.GET.get('nearby', '') == '1'
    home_state = request.user.profile.state if nearby else ''
    if nearby and home_state not in STATE_CODES:
        nearby = False
        home_state = ''
    query = request.GET.get('q', '').strip()

    # --- POST actions dispatched to hub_actions.py ---
    if request.method == 'POST':
        section = request.POST.get('section', '')
        tab = request.POST.get('tab', 'browse')
        if tab not in ('browse', 'post', 'activity'):
            tab = 'browse'
        if section != 'report' and _is_suspended(request.user):
            messages.error(request, 'Your account is suspended. You cannot perform this action until it is lifted.')
            return redirect(f"{reverse('delivery_hub')}?tab={tab}")
        handler = HANDLERS.get(section)
        if handler:
            response = handler(request, tab)
            if request.headers.get('x-requested-with', '') == 'XMLHttpRequest':
                return _shortcut_ajax_response(request)
            return response
        return redirect(f"{reverse('delivery_hub')}?tab={tab}")

    # --- GET: build context and render ---
    my_skills = SkillListing.objects.filter(user=request.user).annotate(
        req_count=Count('hire_requests')
    ).select_related('user')
    hire_requests = HireRequest.objects.filter(
        skill__user=request.user
    ).select_related('client', 'client__profile', 'skill', 'skill__user')
    my_hire_requests = HireRequest.objects.filter(
        client=request.user
    ).select_related('skill', 'skill__user')
    my_calls = SkillCall.objects.filter(client=request.user).select_related('claimed_by', 'listing')
    open_calls = SkillCall.objects.filter(status='open', state=request.user.profile.state or '')[:5]

    stats = {
        'skills_active': my_skills.filter(is_active=True).count(),
        'hire_requests': hire_requests.filter(status__in=['requested', 'accepted', 'awaiting_approval']).count(),
    }

    top_workers = _rating_rows(
        User.objects.filter(skill_ratings_received__isnull=False)
        .annotate(avg=Avg('skill_ratings_received__stars'), cnt=Count('skill_ratings_received'))
        .order_by('-avg', '-cnt')[:5]
    )

    feed = _feed(selected_filter, area, state, nearby, home_state, query, request.user)
    people_state = state if geo else (home_state if nearby else (request.user.profile.state or ''))
    nearby_customers, nearby_workers = [], []
    anchor_lat = anchor_lng = None
    if geo:
        try:
            anchor_lat, anchor_lng = float(geo_lat), float(geo_lng)
        except (TypeError, ValueError):
            anchor_lat = anchor_lng = None
    if anchor_lat is not None:
        nearby_customers, nearby_workers = _nearby_people('', request.user, lat=anchor_lat, lng=anchor_lng)
    elif people_state in STATE_CODES:
        nearby_customers, nearby_workers = _nearby_people(people_state, request.user)
    return render(request, 'delivery/hub.html', {
        'onboarding': get_onboarding(request.user),
        'feed': feed,
        'feed_skills': sum(1 for i in feed if i['kind'] == 'skill'),
        'feed_calls': sum(1 for i in feed if i['kind'] == 'call'),
        'query': query,
        'geo': geo,
        'geo_state': state if geo else '',
        'geo_lat': geo_lat if geo else '',
        'geo_lng': geo_lng if geo else '',
        'map_items': _map_items(feed) + _people_map_items(nearby_customers + nearby_workers),
        'map_center': (float(geo_lat), float(geo_lng)) if geo else (state_coords(request.user.profile.state) or (9.0579, 7.4951)),
        'people_state': people_state,
        'nearby_customers': nearby_customers,
        'nearby_workers': nearby_workers,
        'my_skills': my_skills,
        'hire_requests': hire_requests,
        'my_hire_requests': my_hire_requests,
        'stats': stats,
        'areas': _areas(state),
        'states': _states(),
        'selected_area': area,
        'selected_state': state,
        'selected_filter': selected_filter,
        'nearby': nearby,
        'home_state': home_state,
        'active_tab': request.GET.get('tab', 'browse') if request.GET.get('tab', 'browse') in ('browse', 'post', 'activity') else 'browse',
        'categories': SkillListing.CATEGORY_CHOICES,
        'currency_choices': CURRENCY_CHOICES,
        'state_choices': NIGERIAN_STATES,
        'state_areas': STATE_AREAS,
        'top_workers': top_workers,
        'my_calls': my_calls,
        'open_calls': open_calls,
        'today': timezone.now(),
    })


@login_required
def save_location(request):
    """AJAX POST — save the user's GPS coordinates to their profile."""
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    lat = request.POST.get('lat', '').strip()
    lng = request.POST.get('lng', '').strip()
    try:
        la, lo = float(lat), float(lng)
        if not (-90 <= la <= 90 and -180 <= lo <= 180):
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid coordinates'}, status=400)
    profile = request.user.profile
    profile.latitude = Decimal(str(la))
    profile.longitude = Decimal(str(lo))
    profile.save(update_fields=['latitude', 'longitude'])
    return JsonResponse({'ok': True})


@login_required
def people_near(request):
    """Paginated list of nearby workers and clients with filtering and map."""
    my = request.user.profile
    my_lat, my_lng, geo = _geo_point(request)
    explicit_state = 'state' in request.GET
    if explicit_state:
        state = request.GET.get('state', '').strip()
    else:
        state = my.state
    if geo and not explicit_state:
        state = ''
    if state not in STATE_CODES:
        state = ''
    if state:
        area = request.GET.get('area', '').strip()
        if area and not area_in_state(state, area):
            area = ''
    else:
        area = ''
    role = request.GET.get('role', '').strip()
    if role not in ('worker', 'client'):
        role = ''
    category = request.GET.get('category', '').strip()
    if category not in SKILL_CATEGORIES:
        category = ''

    profiles = UserProfile.objects.filter(
        state__in=STATE_CODES
    ).exclude(user=request.user).select_related('user')
    if state:
        profiles = profiles.filter(state=state)
    if area:
        profiles = profiles.filter(area__icontains=area)
    if role == 'worker':
        profiles = profiles.exclude(role='client')
    elif role == 'client':
        profiles = profiles.exclude(role='worker')

    people = list(profiles)
    aggregates = _people_near_aggregates()

    skills_map = {}
    active_listings = list(SkillListing.objects.filter(is_active=True).order_by('-created_at').select_related('user'))
    for sl in active_listings:
        skills_map.setdefault(sl.user_id, []).append(sl)

    for p in people:
        p.skill_count, p.avg, p.cnt = aggregates.get(p.id, (0, None, 0))
        coords = _profile_coords(p) or state_coords(p.state)
        p.dist_km = _haversine_km(my_lat, my_lng, coords[0], coords[1]) if coords else None
        p.skills = skills_map.get(p.user_id, [])
        p.top_skill = p.skills[0] if p.skills else None

    def sort_key(p):
        dist = p.dist_km if p.dist_km is not None else 99999
        online = (0 if p.available_now else 1) if geo else 0
        return (
            online,
            0 if p.dist_km is not None else 1,
            dist,
            -(p.avg or 0),
            -(p.cnt or 0),
        )

    people.sort(key=sort_key)

    if category:
        people = [p for p in people if any(s.category == category for s in p.skills)]

    for p in people:
        p.rating_fill = round(p.avg) if p.avg else 0
        p.whatsapp = _whatsapp_url(p.phone)
        p.min_wage = minimum_wage_for(p.state)

    paginator = Paginator(people, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'delivery/people_near.html', {
        'people': page_obj.object_list,
        'page_obj': page_obj,
        'areas': sorted(areas_for_state(state)) if state else [],
        'state_choices': NIGERIAN_STATES,
        'state_areas': STATE_AREAS,
        'selected_state': state,
        'selected_area': area,
        'selected_role': role,
        'selected_category': category,
        'categories': SkillListing.CATEGORY_CHOICES,
        'my_state': my.state,
        'my_area': my.area,
        'map_items': _people_map_items(people[:30]),
        'map_center': (my_lat, my_lng) if my_lat is not None else (state_coords(state) or (9.0579, 7.4951)),
        'geo': geo,
    })


@login_required
def skill_call_board(request):
    """Paginated board of open skill calls with distance sorting."""
    if request.method == 'POST':
        section = request.POST.get('section', '')
        if section != 'report' and _is_suspended(request.user):
            messages.error(request, 'Your account is suspended.')
            return redirect('skill_call_board')
        handler = HANDLERS.get(section)
        if handler:
            return handler(request, 'skill_calls')
        return redirect('skill_call_board')
    my = request.user.profile
    my_lat, my_lng, geo = _geo_point(request)
    state = request.GET.get('state', '')
    if not state:
        state = my.state
        if geo and my_lat is not None and my_lng is not None:
            near_state = _nearest_state(my_lat, my_lng)
            if near_state in STATE_CODES:
                state = near_state
    if state not in STATE_CODES:
        state = ''
    category = request.GET.get('category', '').strip()
    if category not in SKILL_CATEGORIES:
        category = ''
    calls = SkillCall.objects.filter(status='open').select_related('client', 'client__profile')
    if state:
        calls = calls.filter(state=state)
    if category:
        calls = calls.filter(category=category)
    call_list = list(calls)
    my_skills = list(SkillListing.objects.filter(user=request.user, is_active=True))
    for c in call_list:
        coords = _profile_coords(c.client.profile) or state_coords(c.state)
        c.dist_km = _haversine_km(my_lat, my_lng, coords[0], coords[1]) if coords else None
        c.my_listings = [s for s in my_skills if s.category == c.category]

    def sort_key(c):
        dist = c.dist_km if c.dist_km is not None else 99999
        return (0 if c.dist_km is not None else 1, dist)

    call_list.sort(key=sort_key)
    paginator = Paginator(call_list, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'delivery/skill_calls.html', {
        'calls': page_obj.object_list,
        'page_obj': page_obj,
        'categories': SkillListing.CATEGORY_CHOICES,
        'state_choices': NIGERIAN_STATES,
        'state_areas': STATE_AREAS,
        'selected_state': state,
        'selected_category': category,
        'my_skills': my_skills,
        'my_state': my.state,
        'geo': geo,
    })


@login_required
def client_profile(request, user_id):
    """Public profile page for a client user."""
    client = get_object_or_404(User, id=user_id)
    profile_obj = getattr(client, 'profile', None)
    calls = SkillCall.objects.filter(client=client).order_by('-created_at')[:10]
    hires_completed = HireRequest.objects.filter(client=client, status='completed').count()
    ratings_given = SkillRating.objects.filter(client=client).count()
    return render(request, 'delivery/client_profile.html', {
        'client': client,
        'profile_obj': profile_obj,
        'calls': calls,
        'hires_completed': hires_completed,
        'ratings_given': ratings_given,
        'member_since': client.date_joined,
        'state_choices': NIGERIAN_STATES,
    })


def _payout_target(user):
    """The payee's saved bank/OPay account, or None."""
    if not user:
        return None
    return getattr(user, 'payout_account', None)


@login_required
def delivery_detail(request, tracking_number):
    """Detail page for a single delivery by tracking number."""
    delivery = get_object_or_404(
        Delivery.objects.select_related('poster', 'rider'),
        tracking_number=tracking_number.upper(),
    )
    money = None
    if delivery.payment_method in ('escrow', 'bank_transfer') and delivery.escrow_amount:
        money = {
            'escrow': delivery.escrow_amount,
            'fee': delivery.commission,
            'net': delivery.escrow_amount - delivery.commission,
            'held': delivery.payment_status == 'held',
            'released': delivery.payment_status == 'released',
            'refunded': delivery.payment_status == 'refunded',
            'bank_transfer': delivery.payment_method == 'bank_transfer',
        }
    payout_target = None
    if request.user.is_staff or request.user == delivery.rider or request.user == delivery.poster:
        payout_target = _payout_target(delivery.rider)
    return render(request, 'delivery/detail.html', {
        'delivery': delivery,
        'money': money,
        'payout_target': payout_target,
    })


@login_required
def my_orders(request):
    """Paginated list of placed and received hire requests."""
    placed = HireRequest.objects.filter(
        client=request.user
    ).select_related('skill', 'skill__user', 'skill__user__profile', 'rating')
    received = HireRequest.objects.filter(
        skill__user=request.user
    ).select_related('client', 'client__profile', 'skill', 'rating')
    placed_page = Paginator(placed, 10).get_page(request.GET.get('page_placed'))
    received_page = Paginator(received, 10).get_page(request.GET.get('page_received'))
    return render(request, 'delivery/orders.html', {
        'placed': placed_page.object_list,
        'placed_page': placed_page,
        'received': received_page.object_list,
        'received_page': received_page,
        'today': timezone.now(),
    })


@login_required
def hire_tracking(request, hire_id):
    """Order tracking page with timeline, status steps, and ETA countdown."""
    hire = get_object_or_404(
        HireRequest.objects.select_related('client', 'client__profile', 'skill', 'skill__user', 'skill__user__profile', 'rating'),
        id=hire_id,
    )
    involved = hire.client_id == request.user.id or hire.skill.user_id == request.user.id
    if not involved:
        messages.error(request, 'Only the client and the worker can view this order tracking.')
        return redirect('my_orders')
    status_index = {
        'requested': 1, 'accepted': 2, 'in_progress': 3,
        'under_review': 4, 'awaiting_approval': 4, 'disputed': 4, 'completed': 5,
    }.get(hire.status)
    worker_rating = hire.skill.user.skill_ratings_received.aggregate(
        avg=Avg('stars'), cnt=Count('stars')
    )
    eta_clock = None
    eta_clock_iso = None
    if hire.eta_set_at and hire.eta_minutes:
        eta_clock = hire.eta_set_at + timezone.timedelta(minutes=hire.eta_minutes)
        eta_clock_iso = eta_clock.strftime('%Y-%m-%dT%H:%M:%S')
    money = None
    if hire.payment_method in ('escrow', 'bank_transfer', 'flutterwave') and hire.escrow_amount:
        money = {
            'escrow': hire.escrow_amount,
            'fee': hire.commission,
            'net': hire.escrow_amount - hire.commission,
            'held': hire.payment_status == 'held',
            'released': hire.payment_status == 'released',
            'refunded': hire.payment_status == 'refunded',
            'bank_transfer': hire.payment_method == 'bank_transfer',
        }
    return render(request, 'delivery/hire_tracking.html', {
        'hire': hire,
        'timeline': hire.tracking_events.all(),
        'hire_status_steps': ['Requested', 'Accepted', 'Work In Progress', 'Under Review', 'Completed'],
        'hire_status_index': status_index,
        'worker_rating': worker_rating,
        'eta_clock': eta_clock,
        'eta_clock_iso': eta_clock_iso,
        'money': money,
        'payout_target': _payout_target(hire.skill.user),
    })


@login_required
def worker_profile(request, user_id):
    """Public profile page for a worker — skills, ratings, stats, verification signals."""
    worker = get_object_or_404(User, id=user_id)
    skills = SkillListing.objects.filter(user=worker).select_related('user').annotate(
        req_count=Count('hire_requests')
    )
    rating = worker.skill_ratings_received.aggregate(
        avg=Avg('stars'), cnt=Count('stars')
    )
    recent_ratings = SkillRating.objects.filter(
        worker=worker
    ).select_related('client').order_by('-created_at')[:10]
    jobs_completed = HireRequest.objects.filter(
        skill__user=worker, status='completed'
    ).count()
    member_since = worker.date_joined
    worker_profile_obj = getattr(worker, 'profile', None)
    verified_signals = {
        'email': bool(worker_profile_obj and worker_profile_obj.email_verified),
        'phone': bool(worker_profile_obj and worker_profile_obj.phone),
        'location': bool(worker_profile_obj and worker_profile_obj.latitude is not None and worker_profile_obj.longitude is not None),
        'bio': bool(worker_profile_obj and worker_profile_obj.bio),
    }
    return render(request, 'delivery/worker_profile.html', {
        'worker': worker,
        'skills': skills,
        'min_wage': minimum_wage_for(worker_profile_obj.state) if worker_profile_obj else 0,
        'avg': rating['avg'],
        'cnt': rating['cnt'],
        'fill': round(rating['avg']) if rating['avg'] else 0,
        'recent_ratings': recent_ratings,
        'categories': SkillListing.CATEGORY_CHOICES,
        'state_choices': NIGERIAN_STATES,
        'jobs_completed': jobs_completed,
        'member_since': member_since,
        'verified_signals': verified_signals,
        'profile_obj': worker_profile_obj,
        'is_own': worker.id == request.user.id,
    })


# ---------------------------------------------------------------------------
# Live location views (worker ↔ client)
# ---------------------------------------------------------------------------

@login_required
def hire_location_toggle(request, hire_id):
    """Worker turns live location sharing on/off for an order."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.skill.user_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the worker can control live location sharing.'}, status=403)
    if request.method == 'POST':
        hire.share_location = not hire.share_location
        hire.save(update_fields=['share_location'])
    return JsonResponse({'ok': True, 'sharing': hire.share_location})


@login_required
def hire_location_ping(request, hire_id):
    """Worker sends their latest GPS position for an order."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.skill.user_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the worker can send location pings.'}, status=403)
    if throttle(f'loc_ping:{request.user.id}', limit=12):
        return JsonResponse({'ok': False, 'error': 'Too many location updates. Slow down.'}, status=429)
    if not hire.share_location:
        return JsonResponse({'ok': False, 'error': 'Live location sharing is off.'}, status=400)
    try:
        lat = Decimal(request.POST.get('lat', '').strip())
        lng = Decimal(request.POST.get('lng', '').strip())
        accuracy = Decimal(request.POST.get('accuracy', '0').strip() or '0')
    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Valid lat and lng are required.'}, status=400)
    now = timezone.now()
    hire.last_lat = lat
    hire.last_lng = lng
    hire.last_location_at = now
    hire.save(update_fields=['last_lat', 'last_lng', 'last_location_at'])
    last = HireLocationPing.objects.filter(hire=hire).order_by('-created_at').first()
    if last is None or (now - last.created_at) >= timezone.timedelta(seconds=30):
        HireLocationPing.objects.create(hire=hire, lat=lat, lng=lng, accuracy=accuracy)
        HireLocationPing.objects.filter(hire=hire, created_at__lt=now - timezone.timedelta(hours=24)).delete()
    return JsonResponse({'ok': True, 'lat': float(lat), 'lng': float(lng), 'at': now.isoformat()})


@login_required
def hire_location_poll(request, hire_id):
    """Client fetches the worker's latest shared location for an order."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.client_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the client can view live location.'}, status=403)
    if throttle(f'loc_poll:{request.user.id}', limit=90):
        return JsonResponse({'ok': False, 'error': 'Too many location requests. Slow down.'}, status=429)
    if not hire.share_location:
        return JsonResponse({'ok': True, 'sharing': False})
    return JsonResponse({
        'ok': True,
        'sharing': True,
        'lat': float(hire.last_lat) if hire.last_lat is not None else None,
        'lng': float(hire.last_lng) if hire.last_lng is not None else None,
        'at': hire.last_location_at.isoformat() if hire.last_location_at else None,
    })


@login_required
def hire_client_location_toggle(request, hire_id):
    """Client turns their live location sharing on/off for an order."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.client_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the client can control their location sharing.'}, status=403)
    if request.method == 'POST':
        hire.client_share_location = not hire.client_share_location
        hire.save(update_fields=['client_share_location'])
    return JsonResponse({'ok': True, 'sharing': hire.client_share_location})


@login_required
def hire_client_location_ping(request, hire_id):
    """Client sends their latest GPS position so the worker can find them."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.client_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the client can send their location.'}, status=403)
    if throttle(f'loc_ping:{request.user.id}', limit=12):
        return JsonResponse({'ok': False, 'error': 'Too many location updates. Slow down.'}, status=429)
    if not hire.client_share_location:
        return JsonResponse({'ok': False, 'error': 'Live location sharing is off.'}, status=400)
    try:
        lat = Decimal(request.POST.get('lat', '').strip())
        lng = Decimal(request.POST.get('lng', '').strip())
    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Valid lat and lng are required.'}, status=400)
    now = timezone.now()
    hire.client_last_lat = lat
    hire.client_last_lng = lng
    hire.client_last_location_at = now
    hire.save(update_fields=['client_last_lat', 'client_last_lng', 'client_last_location_at'])
    return JsonResponse({'ok': True, 'lat': float(lat), 'lng': float(lng), 'at': now.isoformat()})


@login_required
def hire_client_location_poll(request, hire_id):
    """Worker fetches the client's latest shared location for an order."""
    hire = get_object_or_404(HireRequest, id=hire_id)
    if hire.skill.user_id != request.user.id:
        return JsonResponse({'ok': False, 'error': 'Only the worker can view the client location.'}, status=403)
    if throttle(f'loc_poll:{request.user.id}', limit=90):
        return JsonResponse({'ok': False, 'error': 'Too many location requests. Slow down.'}, status=429)
    if not hire.client_share_location:
        return JsonResponse({'ok': True, 'sharing': False})
    return JsonResponse({
        'ok': True,
        'sharing': True,
        'lat': float(hire.client_last_lat) if hire.client_last_lat is not None else None,
        'lng': float(hire.client_last_lng) if hire.client_last_lng is not None else None,
        'at': hire.client_last_location_at.isoformat() if hire.client_last_location_at else None,
    })
