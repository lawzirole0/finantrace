from django.db.models import Q

from accounts.states import STATE_CODES, state_coords
from .helpers import _fmt, _haversine_km, _profile_coords
from .models import SkillCall, SkillListing

SKILL_CATEGORIES = [c[0] for c in SkillListing.CATEGORY_CHOICES]


def _feed(selected_filter, area, state, nearby=False, home_state='', query='', user=None):
    """Build a merged, sorted feed of active skill listings (and matching open
    job calls when a search query is given).

    When a search query is given, matching open job calls are also included so
    one search is synced with every job (skills and job calls).
    """
    q = query.strip()
    skills = SkillListing.objects.filter(is_active=True).select_related('user', 'user__profile')
    calls = None
    if q:
        skills = skills.filter(
            Q(title__icontains=q) | Q(description__icontains=q) | Q(area__icontains=q)
        )
        calls = SkillCall.objects.filter(
            Q(title__icontains=q) | Q(details__icontains=q) | Q(area__icontains=q)
        ).filter(status='open').select_related('client', 'client__profile')

    if area:
        skills = skills.filter(area__icontains=area)
        if calls is not None:
            calls = calls.filter(area__icontains=area)

    if state:
        skills = skills.filter(state=state)
        if calls is not None:
            calls = calls.filter(state=state)

    if nearby and home_state in STATE_CODES:
        skills = skills.filter(state=home_state)
        if calls is not None:
            calls = calls.filter(state=home_state)

    items = []
    if q:
        if selected_filter in SKILL_CATEGORIES:
            skills = skills.filter(category=selected_filter)
            if calls is not None:
                calls = calls.filter(category=selected_filter)
        for s in skills:
            items.append({'kind': 'skill', 'skill': s, 'created_at': s.created_at})
        if calls is not None:
            my_skills = list(SkillListing.objects.filter(user=user, is_active=True)) if user else []
            my_lat = float(user.profile.latitude) if user and user.profile.latitude is not None else None
            my_lng = float(user.profile.longitude) if user and user.profile.longitude is not None else None
            for c in calls:
                coords = _profile_coords(c.client.profile) or state_coords(c.state)
                c.dist_km = _haversine_km(my_lat, my_lng, coords[0], coords[1]) if coords else None
                c.my_listings = [s for s in my_skills if s.category == c.category]
                items.append({'kind': 'call', 'call': c, 'created_at': c.created_at})
        items.sort(key=lambda i: i['created_at'], reverse=True)
        return items[:50]

    if selected_filter in SKILL_CATEGORIES:
        skills = skills.filter(category=selected_filter)
    for s in skills:
        items.append({'kind': 'skill', 'skill': s, 'created_at': s.created_at})

    items.sort(key=lambda i: i['created_at'], reverse=True)
    return items[:50]


def _map_items(feed_items):
    """Convert feed items into map-marker dicts with lat/lng coordinates."""
    map_items = []
    for item in feed_items:
        if item['kind'] == 'call':
            c = item['call']
            coords = _profile_coords(c.client.profile) or state_coords(c.state)
            if coords:
                map_items.append({
                    'kind': 'call',
                    'lat': coords[0],
                    'lng': coords[1],
                    'title': c.title,
                    'sub': f"{c.area or c.state}, open job call",
                    'amount': _fmt(c.budget, c.currency) if c.budget else '',
                    'state': c.state,
                    'url': f"/delivery/skill-calls/?state={c.state}",
                })
        elif item['kind'] == 'skill':
            s = item['skill']
            coords = _profile_coords(s.user.profile) or state_coords(s.state)
            if coords:
                map_items.append({
                    'kind': 'skill',
                    'lat': coords[0],
                    'lng': coords[1],
                    'title': s.title,
                    'sub': f"{s.area}, {s.state}",
                    'amount': _fmt(s.charge, s.currency) if s.charge else '',
                    'state': s.state,
                    'url': f"/delivery/workers/{s.user_id}/",
                })
    return map_items