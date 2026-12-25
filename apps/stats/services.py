"""Reading statistics (project plan section 6.7)."""

from collections import Counter
from datetime import timedelta

from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext

from apps.library.models import ProgressLog, UserBook

Status = UserBook.Status
TOP_AUTHORS = 5


def reading_days(user):
    """Days on which the reader moved forward in some book, oldest first."""
    return list(
        ProgressLog.objects.filter(user_book__user=user, to_page__gt=F("from_page"))
        .values_list("logged_on", flat=True)
        .distinct()
        .order_by("logged_on")
    )


def longest_streak(days):
    best = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best, previous = max(best, run), day
    return best


def current_streak(days):
    """Still alive if the last entry was yesterday: today is not over yet."""
    today = timezone.localdate()
    if not days or (today - days[-1]).days > 1:
        return 0
    seen, day, run = set(days), days[-1], 0
    while day in seen:
        run, day = run + 1, day - timedelta(days=1)
    return run


def finished_books(user):
    return (
        UserBook.objects.filter(user=user, status=Status.FINISHED)
        .select_related("book")
        .prefetch_related("book__authors", "book__genres")
    )


def years(user):
    found = set(
        finished_books(user).exclude(finished_year=None)
        .values_list("finished_year", flat=True)
    )
    found.add(timezone.localdate().year)
    return sorted(found, reverse=True)


def yearly(user, year):
    books = list(finished_books(user).filter(finished_year=year))
    pages = [item.total_pages for item in books if item.total_pages]
    ratings = [item.rating for item in books if item.rating]
    monthly = [0] * 12
    genres, authors = Counter(), Counter()
    for item in books:
        if item.finished_month:
            monthly[item.finished_month - 1] += 1
        genres.update([str(genre) for genre in item.book.genres.all()] or [gettext("Türü yok")])
        authors.update(author.name for author in item.book.authors.all())

    def ranked(counter):
        return sorted(counter.items(), key=lambda pair: (-pair[1], pair[0]))

    return {
        "books": len(books),
        "pages": sum(pages),
        "unknown_pages": len(books) - len(pages),
        "average_length": (sum(pages) * 2 + len(pages)) // (2 * len(pages)) if pages else None,
        "average_rating": sum(ratings) / len(ratings) if ratings else None,
        "ratings": [(star, ratings.count(star)) for star in range(5, 0, -1)],
        "monthly": monthly,
        "unknown_month": sum(1 for item in books if not item.finished_month),
        "genres": ranked(genres),
        "authors": ranked(authors)[:TOP_AUTHORS],
    }


def overall(user):
    """Figures that have no year: abandoned books carry no date."""
    finished = finished_books(user).count()
    abandoned = UserBook.objects.filter(user=user, status=Status.ABANDONED).count()
    ended = finished + abandoned
    return {
        "completion": (finished * 200 + ended) // (2 * ended) if ended else None,
        "streak": current_streak(reading_days(user)),
        "undated": finished_books(user).filter(finished_year=None).count(),
    }
