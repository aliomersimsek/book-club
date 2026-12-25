from django.conf import settings
from django.db import models

from config.models import TimeStampedModel


class UserBadge(TimeStampedModel):
    """A badge is earned once and never taken back. Definitions live in badges.py."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges"
    )
    badge_code = models.CharField(max_length=30)
    earned_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "badge_code"], name="unique_user_badge")
        ]

    def __str__(self):
        return f"{self.user_id}: {self.badge_code}"
