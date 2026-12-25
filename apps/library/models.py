from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy

from apps.catalog.models import Book
from config.models import TimeStampedModel


class UserBook(TimeStampedModel):
    class Status(models.TextChoices):
        READING = "reading", gettext_lazy("Okuyor olduklarım")
        FINISHED = "finished", gettext_lazy("Okuduklarım")
        WANT = "want", gettext_lazy("Okumak istediklerim")
        ABANDONED = "abandoned", gettext_lazy("Yarım kalanlar")

    class Visibility(models.TextChoices):
        PRIVATE = "private", gettext_lazy("Özel")
        PUBLIC = "public", gettext_lazy("Herkese açık")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_books"
    )
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="user_books")
    status = models.CharField(max_length=10, choices=Status, default=Status.WANT)
    current_page = models.PositiveIntegerField(default=0)
    page_count_override = models.PositiveIntegerField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    review = models.TextField(blank=True)
    review_visibility = models.CharField(
        max_length=7, choices=Visibility, default=Visibility.PRIVATE
    )
    # Set from the admin to withhold a public review from other readers.
    review_hidden = models.BooleanField("Yorum gizlendi", default=False)
    started_on = models.DateField(null=True, blank=True)
    finished_year = models.PositiveIntegerField(null=True, blank=True)
    finished_month = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "book"], name="unique_user_book"),
            models.CheckConstraint(
                condition=Q(rating__isnull=True) | Q(rating__gte=1, rating__lte=5),
                name="rating_range",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.book}"

    @property
    def total_pages(self):
        return self.page_count_override or self.book.page_count

    @property
    def percent(self):
        # A finished book is complete even when its page count is unknown.
        if self.status == self.Status.FINISHED:
            return 100
        total = self.total_pages
        if not total:
            return None
        # Integer half-up rounding, clamped to 0-100.
        return min(100, (self.current_page * 200 + total) // (2 * total))

    @property
    def can_rate(self):
        return self.status in (self.Status.FINISHED, self.Status.ABANDONED)


class ProgressLog(TimeStampedModel):
    user_book = models.ForeignKey(UserBook, on_delete=models.CASCADE, related_name="logs")
    logged_on = models.DateField()
    from_page = models.PositiveIntegerField()
    to_page = models.PositiveIntegerField()

    class Meta:
        ordering = ["-logged_on", "-created_at"]

    def __str__(self):
        return f"{self.user_book_id}: {self.from_page}-{self.to_page}"
