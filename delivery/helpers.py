import re
from decimal import Decimal, InvalidOperation
from math import asin, cos, radians, sin, sqrt

from django.contrib.auth.models import User
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.utils.encoding import force_str

from accounts.currencies import format_currency
from accounts.models import UserProfile
from accounts.states import STATE_COORDS, STATE_AREAS, STATE_CODES, areas_for_state, state_coords
from .models import (
    PEOPLE_NEAR_CACHE_KEY,
    DeliveryTracking,
    HireRequest,
    HireStatusEvent,
    SkillListing,
)

SKILL_CATEGORIES = [c[0] for c in SkillListing.CATEGORY_CHOICES]

# Platform charges 5% of every job amount as its fee.
PLATFORM_FEE_RATE = Decimal('0.05')


def platform_commission_for(amount):
    """Commission the platform keeps for a job amount: 5% of the amount."""
    try:
        amount = Decimal(amount)
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('0')
    if amount < 0:
        return Decimal('0')
    return (amount * PLATFORM_FEE_RATE).quantize(Decimal('0.01'))


def _get_id_or_404(model, raw_id, **extra_filters):
    """Fetch a single object by ID, returning 404 for non-integer values."""
    try:
        pk = int(raw_id)
    except (TypeError, ValueError):
        from django.http import Http404
        raise Http404
    return get_object_or_404(model, pk=pk, **extra_filters)


def _haversine_km(lat1, lng1, lat2, lng2):
    """Great-circle distance in kilometres between two lat/lng points."""
    if lat1 is None or lng1 is None or lat2 is None or lng2 is None:
        return None
    dlat = radians(float(lat2) - float(lat1))
    dlng = radians(float(lng2) - float(lng1))
    a = sin(dlat / 2) ** 2 + cos(radians(float(lat1))) * cos(radians(float(lat2))) * sin(dlng / 2) ** 2
    return 6371.0 * 2 * asin(sqrt(a))


def _fmt(amount, currency_code='NGN'):
    """Format a monetary amount as a currency string."""
    return format_currency(amount, currency_code or 'NGN')


def _record_event(delivery, status, note=''):
    """Log a delivery status change in the tracking timeline."""
    DeliveryTracking.objects.create(delivery=delivery, status=status, note=note)


def _record_hire_event(hire, status, note=''):
    """Log a hire order status change in the tracking timeline."""
    HireStatusEvent.objects.create(hire=hire, status=status, note=note)


def _rating_rows(users_qs):
    """Build a list of rating dicts from an annotated user queryset."""
    rows = []
    for u in users_qs:
        avg = float(u.avg)
        rows.append({'user': u, 'avg': avg, 'cnt': u.cnt, 'fill': round(avg)})
    return rows


def _areas(state=''):
    """Get distinct areas for the skill market — either for a state or all."""
    if state:
        return sorted(areas_for_state(state))
    areas = list(SkillListing.objects.filter(is_active=True).values_list('area', flat=True).distinct())
    return sorted(set(a for a in areas if a))


def _states():
    """Get distinct Nigerian states with active skill listings."""
    states = set(
        SkillListing.objects.filter(is_active=True).values_list('state', flat=True)
    )
    return sorted(s for s in states if s in STATE_CODES)


def _nearest_state(lat, lng):
    """Find the closest Nigerian state to a GPS coordinate using haversine."""
    best, best_d = '', float('inf')
    for state, (slat, slng) in STATE_COORDS.items():
        dlat = radians(slat - lat)
        dlng = radians(slng - lng)
        a = sin(dlat / 2) ** 2 + cos(radians(lat)) * cos(radians(slat)) * sin(dlng / 2) ** 2
        d = 6371.0 * 2 * asin(sqrt(a))
        if d < best_d:
            best_d, best = d, state
    return best


def _profile_coords(profile):
    """Extract (lat, lng) tuple from a UserProfile, or None if not set."""
    if profile and profile.latitude is not None and profile.longitude is not None:
        return (float(profile.latitude), float(profile.longitude))
    return None


def _whatsapp_url(phone):
    """Build a WhatsApp deep-link URL from a Nigerian phone number."""
    if phone and re.fullmatch(r'0\d{10}', phone):
        return f'https://wa.me/234{phone[1:]}'
    return ''


def _people_near_aggregates():
    """Cache-backed aggregation of skill counts and average ratings per user profile."""
    from django.db.models import Q
    data = cache.get(PEOPLE_NEAR_CACHE_KEY)
    if data is None:
        from django.db.models import Avg, Count
        rows = (
            UserProfile.objects.filter(state__in=STATE_CODES)
            .annotate(
                skill_count=Count('user__skill_listings', filter=Q(user__skill_listings__is_active=True)),
                avg=Avg('user__skill_ratings_received__stars'),
                cnt=Count('user__skill_ratings_received'),
            )
            .values_list('id', 'skill_count', 'avg', 'cnt')
        )
        data = {pid: (skill_count, avg, cnt) for pid, skill_count, avg, cnt in rows}
        cache.set(PEOPLE_NEAR_CACHE_KEY, data, timeout=300)
    return data


def _people_map_items(people):
    """Convert a list of people profiles into map-marker dicts."""
    items = []
    for p in people:
        coords = _profile_coords(p) or state_coords(p.state)
        if coords:
            sub = f"{p.area}, {p.state}" if p.area else p.state
            if p.role == 'client':
                sub = f"{sub} — needs help" if sub else 'Needs help'
            items.append({
                'kind': 'person',
                'lat': coords[0],
                'lng': coords[1],
                'title': p.user.username,
                'sub': sub,
                'amount': 'Online' if p.available_now else '',
                'state': p.state,
                'url': f"/delivery/workers/{p.user_id}/",
            })
    return items


def _nearby_people(state, exclude_user, lat=None, lng=None):
    """Get sorted lists of nearby customers and workers.

    When ``lat``/``lng`` are given (device location) every individual across
    the country is included and sorted by distance to that point. Otherwise
    only people in ``state`` are returned. Each profile gets its active skill
    listings attached as ``p.skills``. Capped at 30 per group.
    """
    by_distance = lat is not None and lng is not None
    profiles = list(
        UserProfile.objects.filter(state__in=STATE_CODES)
        .exclude(user=exclude_user)
        .select_related('user')
    )
    if not by_distance:
        profiles = [p for p in profiles if p.state == state]
    aggregates = _people_near_aggregates()
    skills_map = {}
    active = SkillListing.objects.filter(is_active=True).select_related('user')
    if not by_distance:
        active = active.filter(state=state)
    for sl in active:
        skills_map.setdefault(sl.user_id, []).append(sl)
    for p in profiles:
        p.skill_count, p.avg, p.cnt = aggregates.get(p.id, (0, None, 0))
        p.rating_fill = round(p.avg) if p.avg else 0
        p.whatsapp = _whatsapp_url(p.phone)
        if p.bio:
            p.bio = force_str(p.bio, strings_only=False, errors='replace')
        p.skills = skills_map.get(p.user_id, [])
        if by_distance:
            coords = _profile_coords(p) or state_coords(p.state)
            p.dist_km = _haversine_km(lat, lng, coords[0], coords[1]) if coords else None
    if by_distance:
        profiles.sort(key=lambda p: (
            0 if p.available_now else 1,
            0 if p.dist_km is not None else 1,
            p.dist_km if p.dist_km is not None else 99999,
            -(p.avg or 0),
            -(p.cnt or 0),
        ))
    else:
        profiles.sort(key=lambda p: (
            0 if p.available_now else 1,
            -(p.avg or 0),
            -(p.cnt or 0),
            -(p.skill_count or 0),
        ))
    customers = [p for p in profiles if p.role == 'client'][:30]
    workers = [p for p in profiles if p.role != 'client'][:30]
    return customers, workers
