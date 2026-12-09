import os
from typing import List, Dict, Optional
from urllib.parse import quote

from django.conf import settings
import requests
from .free_search import fetch_free_results


def get_cse_api_key() -> str:
    key = os.environ.get("GOOGLE_CSE_API_KEY", "")
    if not key:
        key = getattr(settings, 'GOOGLE_CSE_API_KEY', '')
    return key


def get_cse_cx() -> str:
    cx = os.environ.get("GOOGLE_CSE_CX", "")
    if not cx:
        cx = getattr(settings, 'GOOGLE_CSE_CX', '')
    return cx


def search_business_ideas(profession: str, interests: Optional[List[str]] = None) -> List[Dict]:
    api_key = get_cse_api_key()
    cx = get_cse_cx()
    if not api_key or not cx:
        return _try_free_or_fallback(profession, _build_query(profession, interests))

    query = _build_query(profession, interests)

    try:
        resp = requests.get(
            'https://www.googleapis.com/customsearch/v1',
            params={'key': api_key, 'cx': cx, 'q': query, 'num': 6},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get('items', [])
        results = []
        for item in items[:6]:
            results.append({
                'title': item.get('title', ''),
                'snippet': item.get('snippet', ''),
                'link': item.get('link', ''),
                'source': item.get('displayLink', ''),
            })
        if results:
            return results
    except requests.RequestException:
        pass
    return _try_free_or_fallback(profession, query)


def _try_free_or_fallback(profession: str, query: str) -> List[Dict]:
    free_results = fetch_free_results(query)
    if free_results:
        return free_results
    return _fallback_search_results(profession)


def _build_query(profession: str, interests: Optional[List[str]]) -> str:
    base = f"business ideas for {profession} in Nigeria Africa 2026"
    if interests:
        base += f" {' '.join(interests)}"
    return base


def _fallback_search_results(profession: str) -> List[Dict]:
    results = [
        {
            'title': f'Top {profession.title()} Business Opportunities in Nigeria',
            'snippet': f'Discover the most profitable {profession} business ideas and opportunities in Nigeria. Learn about startup costs, market demand, and growth potential.',
            'source': 'businessday.ng',
        },
        {
            'title': f'How to Start a {profession.title()} Business with Little Capital',
            'snippet': f'Practical guide to launching a {profession} business in Nigeria on a budget. Step-by-step plan for entrepreneurs and small business owners.',
            'source': 'nairaland.com',
        },
        {
            'title': 'African Startup Trends & Opportunities 2026',
            'snippet': 'Latest trends in African entrepreneurship and startup funding. Insights on high-growth sectors including fintech, agritech, and clean energy.',
            'source': 'techcabal.com',
        },
        {
            'title': f'{profession.title()} Business Ideas That Make Money in Africa',
            'snippet': f'Curated list of {profession} business ideas with real revenue potential across African markets. Includes case studies and success stories.',
            'source': 'venturesafrica.com',
        },
        {
            'title': 'Digital Business Ideas for African Entrepreneurs',
            'snippet': 'Online business opportunities tailored for African entrepreneurs. E-commerce, SaaS, digital marketing, and remote services with low startup costs.',
            'source': 'sheleadsafrica.org',
        },
        {
            'title': f'Funding Opportunities for {profession.title()} Startups in Nigeria 2026',
            'snippet': f'Grants, loans, and investment opportunities for {profession} businesses in Nigeria. Access capital to grow your venture.',
            'source': 'fundanigeria.ng',
        },
    ]
    for r in results:
        r['link'] = f'https://www.google.com/search?q={quote(r["title"])}'
    return results
