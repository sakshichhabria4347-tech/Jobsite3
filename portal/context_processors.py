"""Global template context processor for CareerConnect."""

from django.db.models import Q

from .models import DirectMessage, Notification, PortalSetting


def portal_context(request):
    """Inject portal settings and unread notification/message counts."""
    try:
        portal_settings = PortalSetting.get_solo()
    except Exception:
        portal_settings = None

    unread_notifications_count = 0
    unread_messages_count = 0
    recent_notifications = []

    if request.user.is_authenticated:
        try:
            unread_qs = Notification.objects.filter(
                user=request.user, is_read=False
            )
            unread_notifications_count = unread_qs.count()
            recent_notifications = list(
                Notification.objects.filter(user=request.user)[:5]
            )
            unread_messages_count = (
                DirectMessage.objects.filter(is_read=False)
                .exclude(sender=request.user)
                .filter(
                    Q(thread__candidate=request.user)
                    | Q(thread__employer=request.user)
                )
                .count()
            )
        except Exception:
            pass

    return {
        "portal_settings": portal_settings,
        "unread_notifications_count": unread_notifications_count,
        "unread_messages_count": unread_messages_count,
        "recent_notifications": recent_notifications,
    }
