from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy

from apps.catalog.models import Book
from config.models import TimeStampedModel


class Club(TimeStampedModel):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_clubs"
    )

    def __str__(self):
        return self.name


class Membership(TimeStampedModel):
    class Role(models.TextChoices):
        OWNER = "owner", gettext_lazy("Yönetici")
        MEMBER = "member", gettext_lazy("Üye")

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=6, choices=Role, default=Role.MEMBER)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["club", "user"], name="unique_membership")
        ]

    def __str__(self):
        return f"{self.club} - {self.user}"


class ClubReading(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", gettext_lazy("Sürüyor")
        COMPLETED = "completed", gettext_lazy("Tamamlandı")

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="readings")
    book = models.ForeignKey(Book, on_delete=models.PROTECT)
    started_on = models.DateField()
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=9, choices=Status, default=Status.ACTIVE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["club"], condition=Q(status="active"), name="one_active_reading_per_club"
            )
        ]

    def __str__(self):
        return f"{self.club}: {self.book}"


class Invitation(TimeStampedModel):
    """Either for one user, or (no invited_user) a link anyone holding it may use."""

    class Status(models.TextChoices):
        PENDING = "pending", gettext_lazy("Bekliyor")
        ACCEPTED = "accepted", gettext_lazy("Kabul edildi")
        DECLINED = "declined", gettext_lazy("Reddedildi")
        CANCELLED = "cancelled", gettext_lazy("İptal edildi")

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="invitations")
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    invited_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
        related_name="club_invitations",
    )
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=9, choices=Status, default=Status.PENDING)

    def __str__(self):
        return f"{self.club}: {self.invited_user or 'link'}"


class ReadingParticipant(TimeStampedModel):
    club_reading = models.ForeignKey(
        ClubReading, on_delete=models.CASCADE, related_name="participants"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    user_book = models.ForeignKey(
        "library.UserBook", null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["club_reading", "user"], name="unique_participant")
        ]

    def __str__(self):
        return f"{self.club_reading} - {self.user}"


class Suggestion(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "open", gettext_lazy("Açık")
        SELECTED = "selected", gettext_lazy("Seçildi")
        ARCHIVED = "archived", gettext_lazy("Arşivlendi")

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="suggestions")
    book = models.ForeignKey(Book, on_delete=models.PROTECT)
    suggested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    note = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=8, choices=Status, default=Status.OPEN)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["club", "book"], condition=Q(status="open"), name="one_open_suggestion"
            )
        ]

    def __str__(self):
        return f"{self.club}: {self.book}"


class SuggestionRating(TimeStampedModel):
    suggestion = models.ForeignKey(Suggestion, on_delete=models.CASCADE, related_name="ratings")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    score = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["suggestion", "user"], name="one_rating_per_member"),
            models.CheckConstraint(
                condition=Q(score__gte=1, score__lte=5), name="suggestion_score_range"
            ),
        ]

    def __str__(self):
        return f"{self.suggestion}: {self.score}"


class Meeting(TimeStampedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", gettext_lazy("Planlandı")
        CANCELLED = "cancelled", gettext_lazy("İptal edildi")
        DONE = "done", gettext_lazy("Yapıldı")

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="meetings")
    club_reading = models.ForeignKey(
        ClubReading, null=True, blank=True, on_delete=models.SET_NULL, related_name="meetings"
    )
    starts_at = models.DateTimeField()
    location_or_link = models.CharField(max_length=300, blank=True)
    note = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=9, choices=Status, default=Status.PLANNED)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["club"], condition=Q(status="planned"),
                name="one_planned_meeting_per_club",
            )
        ]

    def __str__(self):
        return f"{self.club}: {self.starts_at:%Y-%m-%d %H:%M}"

    @property
    def is_link(self):
        return self.location_or_link.startswith(("https://", "http://"))
