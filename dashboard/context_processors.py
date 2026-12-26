from django.core.cache import cache
from applications.models import Application, ApplicationStatus
from members.models import MemberProfile
from events.models import Event
from accounts.models import InAppNotification

GLOBAL_STATS_CACHE_KEY = 'techclub:global_stats_counts'
GLOBAL_STATS_CACHE_TTL = 60  # seconds


def invalidate_global_stats_cache(**kwargs):
    cache.delete(GLOBAL_STATS_CACHE_KEY)


def global_stats(request):
    stats = cache.get(GLOBAL_STATS_CACHE_KEY)
    if stats is None:
        try:
            stats = {
                'pending_apps_count': Application.objects.filter(status=ApplicationStatus.PENDING).count(),
                'total_members_count': MemberProfile.objects.count(),
                'upcoming_events_count': Event.objects.filter(status='OPEN').count(),
            }
            cache.set(GLOBAL_STATS_CACHE_KEY, stats, GLOBAL_STATS_CACHE_TTL)
        except Exception:
            stats = {
                'pending_apps_count': 0,
                'total_members_count': 0,
                'upcoming_events_count': 0,
            }

    unread_notifications_count = 0
    recent_notifications = []

    if hasattr(request, 'user') and request.user.is_authenticated:
        try:
            unread_notifications_count = InAppNotification.objects.filter(recipient=request.user, is_read=False).count()
            recent_notifications = list(InAppNotification.objects.filter(recipient=request.user).order_by('-created_at')[:6])
        except Exception:
            unread_notifications_count = 0
            recent_notifications = []

    return {
        'pending_apps_count': stats['pending_apps_count'],
        'total_members_count': stats['total_members_count'],
        'upcoming_events_count': stats['upcoming_events_count'],
        'unread_notifications_count': unread_notifications_count,
        'recent_notifications': recent_notifications,
    }
