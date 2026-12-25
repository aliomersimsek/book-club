"""Library business rules (project plan sections 6.2 and 6.3)."""

import uuid

from django.db import transaction
from django.db.models import Count, F
from django.utils import timezone
from django.utils.translation import gettext, gettext_lazy

from apps.catalog import services as catalog
from apps.catalog.models import Book
from apps.catalog.text import normalize
from apps.stats import badges

from .models import ProgressLog, UserBook

Status = UserBook.Status

SORTS = {
    "added": gettext_lazy("Eklenme"),
    "rating": gettext_lazy("Puan"),
    "read": gettext_lazy("Okuma tarihi"),
    "title": gettext_lazy("Ad"),
}


class LibraryError(Exception):
    """A rule violation with a message that can be shown to the user."""


def _log(user_book, from_page, to_page):
    if from_page != to_page:
        ProgressLog.objects.create(
            user_book=user_book,
            logged_on=timezone.localdate(),
            from_page=from_page,
            to_page=to_page,
        )


def _apply_status(user_book, status, dated=True):
    previous = user_book.status
    today = timezone.localdate()
    user_book.status = status
    if status != Status.FINISHED:
        user_book.finished_year = user_book.finished_month = None
    if status == Status.READING and not user_book.started_on:
        user_book.started_on = today
    if status == Status.FINISHED and previous != Status.FINISHED:
        if dated:
            user_book.finished_year, user_book.finished_month = today.year, today.month
        total = user_book.total_pages
        if total:
            # Only a book that was being read counts as pages read today; shelving an
            # old read must not inflate statistics or streaks.
            if previous == Status.READING:
                _log(user_book, user_book.current_page, total)
            user_book.current_page = total


@transaction.atomic
def change_status(user_book, status):
    if status not in Status.values:
        raise LibraryError(gettext("Geçersiz raf."))
    if status == user_book.status:
        return user_book
    if status == Status.READING and user_book.status == Status.FINISHED:
        # Re-reading is out of scope, so this is a correction: start over from zero.
        user_book.current_page = 0
    _apply_status(user_book, status)
    user_book.save()
    badges.award(user_book.user)
    return user_book


@transaction.atomic
def add_book(user, *, status, title, author_names, isbn13=None, genres=(), cover=None, **fields):
    """Return (user_book, created); an already shelved book is returned untouched."""
    shelved = find_shelved(user, title, author_names, isbn13)
    if shelved:
        return shelved, False
    book = catalog.find_existing(user, title, author_names, isbn13)
    if book is None:
        book = catalog.create_book(
            title=title,
            author_names=author_names,
            genres=genres,
            created_by=user,
            isbn13=isbn13,
            **fields,
        )
        if cover is not None:
            book.cover_file.save(f"{uuid.uuid4().hex}.jpg", cover)
    return shelve(user, book, status)


def find_shelved(user, title, author_names, isbn13=None):
    """The user's record for this book, whether it matches by ISBN or by title and authors."""
    mine = UserBook.objects.filter(user=user).select_related("book")
    if isbn13:
        match = mine.filter(book__isbn13=isbn13).first()
        if match:
            return match
    for item in mine.filter(book__title_key=normalize(title)).prefetch_related("book__authors"):
        if catalog.same_book(item.book, title, author_names):
            return item
    return None


@transaction.atomic
def shelve(user, book, status):
    user_book, created = UserBook.objects.get_or_create(
        user=user, book=book, defaults={"status": Status.WANT}
    )
    if created and status != Status.WANT:
        if status not in Status.values:
            raise LibraryError(gettext("Geçersiz raf."))
        # A book shelved straight as read was finished at an unknown time, not today.
        _apply_status(user_book, status, dated=False)
        user_book.save()
        badges.award(user)
    return user_book, created


def add_external(user, data, status):
    """Shelve a search result, unless the user already has this book."""
    shelved = find_shelved(user, data.title, data.authors, data.isbn13)
    if shelved:
        return shelved, False
    return shelve(user, catalog.import_book(data), status)


@transaction.atomic
def remove_book(user_book):
    """Delete the user's record and history. Shared catalog books stay."""
    book_id, user = user_book.book_id, user_book.user
    user_book.delete()
    # A private manual entry nobody else can see would only linger with its old mistakes.
    catalog.delete_unused_own_books(Book.objects.filter(pk=book_id, created_by=user))


def public_reviews(user_book):
    """Other readers' public reviews of the same book. Private ones are never returned."""
    return (
        UserBook.objects.filter(
            book=user_book.book_id,
            review_visibility=UserBook.Visibility.PUBLIC,
            review_hidden=False,
        )
        .exclude(user=user_book.user_id)
        .exclude(review="")
        .select_related("user__profile")
        .order_by("-updated_at")[:50]
    )


@transaction.atomic
def set_page(user_book, page):
    """Record the current page. Return True when the last page has been reached."""
    if user_book.status != Status.READING:
        raise LibraryError(gettext("Sayfa yalnızca okuduğun kitaplar için güncellenir."))
    if page < 0:
        raise LibraryError(gettext("Sayfa numarası negatif olamaz."))
    total = user_book.total_pages
    if total and page > total:
        raise LibraryError(
            gettext("Bu kitap %(total)s sayfa; daha büyük bir sayfa giremezsin.") % {"total": total}
        )
    _log(user_book, user_book.current_page, page)
    user_book.current_page = page
    user_book.save()
    badges.award(user_book.user)
    return bool(total) and page == total


def set_page_count(user_book, count):
    """Set the page count of the reader's own edition; None falls back to the book's."""
    if count is not None and count < 1:
        raise LibraryError(gettext("Sayfa sayısı en az 1 olmalı."))
    total = count or user_book.book.page_count
    if user_book.status == Status.FINISHED and total:
        user_book.current_page = total
    elif total and user_book.current_page > total:
        raise LibraryError(
            gettext("Kaldığın sayfa (%(page)s) bu sayıdan büyük.")
            % {"page": user_book.current_page}
        )
    user_book.page_count_override = count
    user_book.save()
    badges.award(user_book.user)


def set_rating(user_book, rating):
    if not user_book.can_rate:
        raise LibraryError(
            gettext("Yalnızca bitirdiğin veya yarım bıraktığın kitaplara puan verebilirsin.")
        )
    if rating is not None and rating not in range(1, 6):
        raise LibraryError(gettext("Puan 1 ile 5 arasında olmalı."))
    user_book.rating = rating
    user_book.save()


def set_review(user_book, review, visibility):
    if visibility not in UserBook.Visibility.values:
        raise LibraryError(gettext("Geçersiz görünürlük seçimi."))
    user_book.review = review.strip()
    user_book.review_visibility = visibility
    user_book.save()
    badges.award(user_book.user)


def set_finished_date(user_book, year, month):
    if user_book.status != Status.FINISHED:
        raise LibraryError(gettext("Okuma tarihi yalnızca okuduğun kitaplar için girilir."))
    today = timezone.localdate()
    if month and not year:
        raise LibraryError(gettext("Ay seçtiysen yılı da gir."))
    if month and month not in range(1, 13):
        raise LibraryError(gettext("Geçersiz ay."))
    if year and year < 1900:
        raise LibraryError(gettext("Yıl 1900 veya sonrası olmalı."))
    if year and (year, month or 1) > (today.year, today.month):
        raise LibraryError(gettext("Gelecek bir tarih giremezsin."))
    user_book.finished_year, user_book.finished_month = year, month
    user_book.save()
    badges.award(user_book.user)


def shelf(user, status, query="", genre="", sort="added"):
    books = (
        UserBook.objects.filter(user=user, status=status)
        .select_related("book")
        .prefetch_related("book__authors", "book__genres")
    )
    if query:
        books = books.filter(book__search_text__contains=normalize(query))
    if genre:
        books = books.filter(book__genres__slug=genre)
    order = {
        "added": ["-created_at"],
        "rating": [F("rating").desc(nulls_last=True), "-created_at"],
        "read": [
            F("finished_year").desc(nulls_last=True),
            F("finished_month").desc(nulls_last=True),
            "-created_at",
        ],
        "title": ["book__title_key"],
    }
    return books.order_by(*order.get(sort, order["added"]), "-pk")


def shelf_counts(user):
    rows = UserBook.objects.filter(user=user).values("status").annotate(total=Count("id"))
    counts = {row["status"]: row["total"] for row in rows}
    return {status: counts.get(status, 0) for status in Status.values}
