from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext, gettext_lazy

from config.models import TimeStampedModel

from .text import normalize


class Author(TimeStampedModel):
    name = models.CharField(max_length=200, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Genre(TimeStampedModel):
    slug = models.SlugField(unique=True)
    name_tr = models.CharField(max_length=80)

    class Meta:
        ordering = ["name_tr"]

    def __str__(self):
        return gettext(self.name_tr)


class BookQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Shared catalog books (no creator) plus the user's own manual entries."""
        return self.filter(Q(created_by__isnull=True) | Q(created_by=user))


class Book(TimeStampedModel):
    class Source(models.TextChoices):
        GOOGLE = "google", "Google Books"
        OPEN_LIBRARY = "openlibrary", "Open Library"
        MANUAL = "manual", gettext_lazy("Elle giriş")

    title = models.CharField(max_length=300)
    subtitle = models.CharField(max_length=300, blank=True)
    authors = models.ManyToManyField(Author, related_name="books")
    genres = models.ManyToManyField(Genre, related_name="books", blank=True)
    # NULL rather than "" so that books without an ISBN never collide.
    isbn13 = models.CharField(max_length=13, null=True, blank=True)  # noqa: DJ001
    isbn10 = models.CharField(max_length=10, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    published_year = models.PositiveIntegerField(null=True, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    language = models.CharField(max_length=10, blank=True)
    description = models.TextField(blank=True)
    cover_url = models.URLField(max_length=500, blank=True)
    cover_file = models.ImageField(upload_to="covers/", max_length=500, blank=True)
    source = models.CharField(max_length=20, choices=Source, default=Source.MANUAL)
    source_id = models.CharField(max_length=100, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    # SQLite cannot case-fold Turkish letters, so searching and sorting use folded copies.
    title_key = models.CharField(max_length=300, blank=True, editable=False)
    search_text = models.TextField(blank=True, editable=False)

    objects = BookQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["isbn13"], condition=Q(created_by__isnull=True), name="unique_shared_isbn13"
            ),
            models.UniqueConstraint(fields=["isbn13", "created_by"], name="unique_own_isbn13"),
            models.UniqueConstraint(
                fields=["source", "source_id"],
                condition=Q(created_by__isnull=True) & ~Q(source_id=""),
                name="unique_shared_source_id",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def cover(self):
        return self.cover_file.url if self.cover_file else self.cover_url

    @property
    def source_url(self):
        if self.source == self.Source.GOOGLE:
            return f"https://books.google.com/books?id={self.source_id}"
        if self.source == self.Source.OPEN_LIBRARY:
            return f"https://openlibrary.org{self.source_id}"
        return ""

    @property
    def author_names(self):
        return ", ".join(author.name for author in self.authors.all())

    def refresh_search_text(self):
        """Call after authors change; many-to-many edits do not trigger save()."""
        parts = [self.title, self.subtitle, self.isbn13 or "", self.isbn10]
        parts += [author.name for author in self.authors.all()]
        self.title_key = normalize(self.title)
        self.search_text = normalize(" ".join(filter(None, parts)))
        self.save(update_fields=["title_key", "search_text", "updated_at"])
