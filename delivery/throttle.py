import time

from django.core.cache import cache


def throttle(key, limit, period=60, block=300):
    """Rate-limit a per-user action.

    Returns True when the caller is over the ``limit`` for ``period``
    seconds (and is then blocked for ``block`` seconds). Uses the Django
    cache (LocMem in dev, Redis when configured) so it works anywhere.
    """
    now = int(time.time())
    bucket = f'throttle:{key}'
    data = cache.get(bucket, {'t': [], 'blocked_until': 0})
    if data.get('blocked_until', 0) > now:
        return True
    stamps = [t for t in data.get('t', []) if t > now - period]
    stamps.append(now)
    blocked = len(stamps) > limit
    data['t'] = stamps
    if blocked:
        data['blocked_until'] = now + block
    cache.set(bucket, data, timeout=period + block + 60)
    return blocked
