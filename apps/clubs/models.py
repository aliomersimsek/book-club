from django.conf import settings
from django.db import models
from django.db.models import Q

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
        OWNER = "owner", "Sahip"
        MEMBER = "member", "Üye"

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
        ACTIVE = "active", "Sürüyor"
        COMPLETED = "completed", "Tamamlandı"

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
