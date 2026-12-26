from django.conf import settings
from django.core.cache import cache


def get_client_ip(request):
    """
    Extracts the client's remote IP address safely.
    - When TRUST_PROXY_HEADERS is False, always uses REMOTE_ADDR (unspoofable).
    - When behind TRUSTED_PROXY_COUNT verified reverse proxies (e.g. Nginx, Vercel, Render),
      selects the rightmost client hop appended by the trusted proxy chain rather than the
      attacker-controlled leftmost X-Forwarded-For value.
    """
    if not request:
        return '127.0.0.1'

    if getattr(settings, 'TRUST_PROXY_HEADERS', False):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if x_forwarded_for:
            parts = [p.strip() for p in x_forwarded_for.split(',') if p.strip()]
            if parts:
                proxy_count = max(1, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 1)))
                idx = max(0, len(parts) - proxy_count)
                return parts[idx]

    return request.META.get('REMOTE_ADDR', '127.0.0.1')


def is_rate_limited(action_prefix, identifier, max_attempts=5, lockout_seconds=900):
    """
    Checks if a given action has exceeded max_attempts within lockout_seconds.
    Returns: (is_blocked: bool, remaining_lockout_seconds: int)
    """
    cache_key = f"ratelimit:{action_prefix}:{identifier}"
    record = cache.get(cache_key)
    if not record:
        return False, 0

    count = record.get('count', 0) if isinstance(record, dict) else int(record)
    if count >= max_attempts:
        return True, lockout_seconds
    return False, 0


def record_failed_action(action_prefix, identifier, max_attempts=5, lockout_seconds=900):
    """
    Increments the failure counter for the given action and identifier.
    """
    cache_key = f"ratelimit:{action_prefix}:{identifier}"
    record = cache.get(cache_key)
    if not record:
        cache.set(cache_key, {'count': 1}, timeout=lockout_seconds)
    else:
        count = record.get('count', 0) if isinstance(record, dict) else int(record)
        cache.set(cache_key, {'count': count + 1}, timeout=lockout_seconds)


def clear_rate_limit(action_prefix, identifier):
    """
    Clears the rate limit upon successful authentication/verification.
    """
    cache_key = f"ratelimit:{action_prefix}:{identifier}"
    cache.delete(cache_key)
