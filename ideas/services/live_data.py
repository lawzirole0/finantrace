import hashlib
import re
import threading
from typing import List, Dict, Optional
from urllib.parse import quote

import requests
from django.core.cache import cache

from .google_search import get_cse_api_key, get_cse_cx
from .free_search import fetch_free_results, contains_stats

_MAX_ITEMS = 6
_CACHE_TTL = 7 * 24 * 60 * 60


def _cache_key(kind: str, *parts: str) -> str:
    raw = '::'.join(parts).lower().strip()
    slug = re.sub(r'[^a-z0-9_.-]+', '-', raw).strip('-')
    digest = hashlib.md5(raw.encode('utf-8')).hexdigest()[:8]
    return f'{kind}:{slug}-{digest}'


def _search_link(query: str) -> str:
    return f'https://www.google.com/search?q={quote(query)}'

_fetch_locks: Dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(key: str) -> threading.Lock:
    with _locks_guard:
        lock = _fetch_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _fetch_locks[key] = lock
        return lock


def get_scaling_insights(title: str, industry: str = "", limit: Optional[int] = None) -> List[Dict]:
    if limit is None:
        limit = _MAX_ITEMS
    cache_key = _cache_key('scaling', title, industry)
    cached = cache.get(cache_key)
    if cached:
        return cached[:limit]

    fallback = _fallback_scaling_results(title, industry)
    lock = _lock_for(cache_key)
    if lock.acquire(blocking=False):
        def worker():
            try:
                results = _fetch_scaling_results(title, industry)
                if results:
                    cache.set(cache_key, results, timeout=_CACHE_TTL)
            finally:
                lock.release()

        threading.Thread(target=worker, daemon=True).start()
    return fallback[:limit]


def _fetch_scaling_results(title: str, industry: str) -> List[Dict]:
    query = _build_scaling_query(title, industry)
    results = _search_cse(query) or fetch_free_results(query)
    if results:
        return results
    return _fallback_scaling_results(title, industry)


def get_live_stats(query: str, limit: int = _MAX_ITEMS) -> List[Dict]:
    query = query.strip()
    if not query:
        return []
    cache_key = _cache_key('stats', query)
    cached = cache.get(cache_key)
    if cached:
        return cached[:limit]

    lock = _lock_for(cache_key)
    with lock:
        cached = cache.get(cache_key)
        if cached:
            return cached[:limit]
        results = _fetch_stats_results(query)
        if results:
            cache.set(cache_key, results, timeout=_CACHE_TTL)
        return results[:limit]


def _fetch_stats_results(query: str) -> List[Dict]:
    results = _search_cse(query) or fetch_free_results(query)
    if results:
        for r in results:
            r.setdefault('has_stats', contains_stats(r.get('title', ''), r.get('snippet', '')))
        return results
    return _fallback_stats_results(query)


def _search_cse(query: str) -> List[Dict]:
    api_key = get_cse_api_key()
    cx = get_cse_cx()
    if not api_key or not cx:
        return []

    try:
        resp = requests.get(
            'https://www.googleapis.com/customsearch/v1',
            params={'key': api_key, 'cx': cx, 'q': query, 'num': _MAX_ITEMS, 'dateRestrict': 'y'},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get('items', [])
        results = []
        for item in items[:_MAX_ITEMS]:
            results.append({
                'title': item.get('title', ''),
                'snippet': item.get('snippet', ''),
                'link': item.get('link', ''),
                'source': item.get('displayLink', ''),
            })
        return results
    except requests.RequestException:
        return []


def _fallback_stats_results(query: str) -> List[Dict]:
    name = query.title()
    results = [
        {
            'title': f'{name} - Market Size & Growth Statistics Nigeria',
            'snippet': f'Latest statistics and benchmarks for "{query}" in Nigeria. Compare market size, demand trends, and revenue figures before you start.',
            'source': 'businessday.ng',
            'has_stats': True,
        },
        {
            'title': f'Average Startup Cost for a {name} Business',
            'snippet': 'Real-world cost breakdown: registration, equipment, and working capital. Typical Nigerian startups budget between ₦250,000 and ₦1.5m to launch.',
            'source': 'fundanigeria.ng',
            'has_stats': True,
        },
        {
            'title': f'{name} Industry Revenue & Profit Benchmarks',
            'snippet': 'What similar businesses actually earn. Average monthly revenue, profit margins, and payback periods for this kind of venture in West Africa.',
            'source': 'venturesafrica.com',
            'has_stats': True,
        },
        {
            'title': 'Nigeria Small Business Statistics 2026',
            'snippet': 'SMEs contribute about 48% of Nigeria\u2019s GDP. See survival rates, failure drivers, and which sectors are growing fastest right now.',
            'source': 'techcabal.com',
            'has_stats': True,
        },
        {
            'title': f'Customer Demand Data for {name} Businesses',
            'snippet': 'Search volume, population reach, and spending patterns that show how many potential customers actually exist for this business.',
            'source': 'sheleadsafrica.org',
            'has_stats': True,
        },
        {
            'title': f'Comparative Data: {name} vs Other Business Options',
            'snippet': 'Side-by-side numbers on profitability, competition, and entry barriers to help you decide if this is the right opportunity.',
            'source': 'nairaland.com',
            'has_stats': False,
        },
    ]
    for r in results:
        r['link'] = _search_link(r['title'])
    return results


def _build_scaling_query(title: str, industry: str) -> str:
    keywords = " ".join(w for w in title.split() if len(w) > 2)
    if industry:
        keywords = f"{keywords} {industry}"
    return f"{keywords} business Nigeria scale growth expansion management 2026".strip()


def _fallback_scaling_results(title: str, industry: str) -> List[Dict]:
    name = title.title()
    results = [
        {
            'title': f'How to Scale a {name} Business in Nigeria',
            'snippet': f'Practical steps to grow your {title} business beyond your first customers. Learn about reinvestment, hiring, and expanding into new locations.',
            'source': 'businessday.ng',
        },
        {
            'title': 'Growth Strategies for Small Businesses in Africa',
            'snippet': 'Proven playbooks for scaling African SMEs - operations, pricing, team building, and customer retention for sustainable growth.',
            'source': 'techcabal.com',
        },
        {
            'title': 'How to Hire and Manage Your First Employees',
            'snippet': 'A guide for small business owners on recruiting, training, and managing staff in Nigeria, including legal requirements and payroll basics.',
            'source': 'fundanigeria.ng',
        },
        {
            'title': f'Scaling Your {name} Business Without Breaking Your Budget',
            'snippet': f'Cost-effective ways to expand a {title} venture - automation tools, outsourcing, and partnerships that keep margins healthy while you grow.',
            'source': 'venturesafrica.com',
        },
        {
            'title': 'Common Growth Mistakes Nigerian Startups Make',
            'snippet': 'Lessons from founders who scaled too fast - why cash flow, bookkeeping, and focus matter more than chasing every opportunity.',
            'source': 'nairaland.com',
        },
        {
            'title': f'Funding Options to Grow Your {name} Business',
            'snippet': f'Loans, grants, and investors available to scale {title} businesses in Nigeria. Understand what lenders and VCs look for before you apply.',
            'source': 'sheleadsafrica.org',
        },
    ]
    for r in results:
        r['link'] = _search_link(r['title'])
    return results
