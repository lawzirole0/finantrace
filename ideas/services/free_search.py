import html as html_lib
import re
from typing import List, Dict
from urllib.parse import urlparse, parse_qs, unquote, quote
from html.parser import HTMLParser
import requests

_DDG_URL = 'https://html.duckduckgo.com/html/'
_JINA_READER_URL = 'https://r.jina.ai/'
_UA = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
)
_HEADERS = {
    'User-Agent': _UA,
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
}

_STAT_PATTERN = re.compile(
    r'(?:\d[\d,.]*\s*(?:%|₦|\$|€|£|k|K|m|M|b|B|kg|g|lakh|crore)'
    r'|(?:₦|\$|€|£)\s*\d[\d,.]*'
    r'|\d{4}\s*(?:-|–)\s*\d{4})'
)

_TITLE_RE = re.compile(r'^## \[([^\]]+)\]\(([^)]+)\)', re.M)
_SNIPPET_RE = re.compile(r'\[([^\]]{20,})\]\(([^)]+)\)')


def _first_snippet(segment: str) -> str:
    for match in _SNIPPET_RE.finditer(segment):
        text = match.group(1)
        if text.startswith('!') or ' ' not in text:
            continue
        return re.sub(r'\*\*+', '', ' '.join(text.split()))
    return ''


def contains_stats(*texts: str) -> bool:
    for text in texts:
        if _STAT_PATTERN.search(text):
            return True
    return False


def fetch_free_results(query: str, num: int = 6) -> List[Dict]:
    query = query.strip()
    if not query:
        return []
    direct = _fetch_direct_ddg(query)
    if direct:
        return direct[:num]
    return _fetch_via_jina(query, num)


def _fetch_direct_ddg(query: str) -> List[Dict]:
    try:
        resp = requests.get(_DDG_URL, params={'q': query}, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
    except requests.RequestException:
        return []
    if 'result__a' not in resp.text:
        return []
    parser = _DDGResultParser()
    parser.feed(resp.text)
    results = parser.results
    for r in results:
        r['has_stats'] = contains_stats(r['title'], r['snippet'])
    return results


def _fetch_via_jina(query: str, num: int) -> List[Dict]:
    target = 'https://html.duckduckgo.com/html/?q=' + quote(query)
    try:
        resp = requests.get(
            _JINA_READER_URL + target,
            headers={'User-Agent': 'Mozilla/5.0'},
            timeout=30,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return []
    return parse_free_results(resp.text, num)


def parse_free_results(markdown_text: str, num: int = 6) -> List[Dict]:
    results: List[Dict] = []
    matches = list(_TITLE_RE.finditer(markdown_text))
    for i, match in enumerate(matches):
        if len(results) >= num:
            break
        title = re.sub(r'\*\*+', '', match.group(1)).strip()
        link = _resolve_link(match.group(2))
        if not title or not link:
            continue
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown_text)
        segment = markdown_text[match.end():end]
        snippet = _first_snippet(segment)
        results.append({
            'title': title,
            'snippet': snippet,
            'link': link,
            'source': urlparse(link).netloc,
            'has_stats': False,
        })
    for r in results:
        r['has_stats'] = contains_stats(r['title'], r['snippet'])
    return results


def _resolve_link(href: str) -> str:
    href = html_lib.unescape(href)
    parsed = urlparse(href)
    if parsed.netloc.endswith('duckduckgo.com'):
        target = parse_qs(parsed.query).get('uddg', [''])[0]
        if target:
            href = unquote(target)
    if href.startswith('//'):
        href = 'https:' + href
    return href


class _DDGResultParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._in_title = False
        self._in_snippet = False
        self._pending_link = ''
        self._title_parts: List[str] = []
        self._snippet_parts: List[str] = []
        self.results: List[Dict] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'a' and 'result__a' in classes:
            self._in_title = True
            self._pending_link = attrs.get('href', '')
            self._title_parts = []
        elif tag == 'a' and 'result__snippet' in classes:
            self._in_snippet = True
            self._snippet_parts = []
            if not self._pending_link:
                self._pending_link = attrs.get('href', '')

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)
        elif self._in_snippet:
            self._snippet_parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self._in_title:
            title = html_lib.unescape(' '.join(''.join(self._title_parts).split()))
            link = _resolve_link(self._pending_link)
            if title and link:
                self.results.append({
                    'title': title,
                    'snippet': '',
                    'link': link,
                    'source': urlparse(link).netloc,
                    'has_stats': False,
                })
            self._in_title = False
        elif tag == 'a' and self._in_snippet:
            if self.results:
                snippet = html_lib.unescape(' '.join(''.join(self._snippet_parts).split()))
                self.results[-1]['snippet'] = snippet
            self._in_snippet = False
