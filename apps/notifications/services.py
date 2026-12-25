from django.conf import settings
from django.utils import timezone, translation

from .models import Notification


def notify(user, *, kind, dedupe_key, title, body="", url=""):
    """Create the notification once; repeating the same event changes nothing."""
    profile = getattr(user, "profile", None)
    with translation.override(profile.language if profile else settings.LANGUAGE_CODE):
        Notification.objects.get_or_create(
            user=user,
            dedupe_key=dedupe_key,
            defaults={"kind": kind, "title": str(title)[:200], "body": str(body)[:500], "url": url},
        )


def unread_count(user):
    return Notification.objects.filter(user=user, read_at__isnull=True).count()


def mark_read(queryset):
    queryset.filter(read_at__isnull=True).update(read_at=timezone.now())
