import hashlib
import json
import time
from dataclasses import dataclass, field

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils.translation import gettext

from . import google_books, open_library
from .external import SourceError
from .genres import map_categories
from .isbn import clean, to_isbn13
from .models import Author, Book, Genre
from .text import normalize

RESULT_TTL = 60 * 60
SEARCHES_PER_MINUTE = 20
SEARCHES_PER_DAY = 200


class SearchLimit(Exception):
    pass


@dataclass
class SearchResults:
    local: list = field(default_factory=list)
    external: list = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    source_name: str = ""
    isbn: str = ""


def split_authors(value):
    names = [" ".join(name.split()) for name in (value or "").split(",")]
    return list(dict.fromkeys(name for name in names if name))


def parse_isbn(value):
    """Return the ISBN-13 if the whole query is a valid ISBN, else an empty string."""
    if any(ch.isalpha() and ch not in "xX" for ch in value):
        return ""
    try:
        return to_isbn13(clean(value))[0]
    except ValueError:
        return ""


def same_book(book, title, author_names):
    return book.title_key == normalize(title) and {
        normalize(author.name) for author in book.authors.all()
    } == {normalize(name) for name in author_names}


def find_existing(user, title, author_names, isbn13=None):
    """Match by ISBN, else by title and authors, among the books this user may see."""
    visible = Book.objects.visible_to(user)
    if isbn13:
        # The user's own entry wins over a shared one with the same ISBN.
        matches = list(visible.filter(isbn13=isbn13))
        matches.sort(key=lambda book: book.created_by_id is None)
        return matches[0] if matches else None
    for book in visible.filter(title_key=normalize(title)).prefetch_related("authors"):
        if same_book(book, title, author_names):
            return book
    return None


@transaction.atomic
def create_book(*, title, author_names, genres=(), created_by=None, **fields):
    book = Book.objects.create(title=title, created_by=created_by, **fields)
    book.authors.set([Author.objects.get_or_create(name=name)[0] for name in author_names])
    book.genres.set(genres)
    book.refresh_search_text()
    return book


def delete_unused_own_books(user_books_qs):
    """Delete manual books (and their cover files) that nothing refers to any more."""
    unused = list(user_books_qs.filter(
        user_books__isnull=True, clubreading__isnull=True, suggestion__isnull=True
    ).distinct())
    if not unused:
        return
    covers = [(book.cover_file.storage, book.cover_file.name) for book in unused if book.cover_file]
    author_ids = list(Author.objects.filter(books__in=unused).values_list("pk", flat=True))
    Book.objects.filter(pk__in=[book.pk for book in unused]).delete()
    Author.objects.filter(pk__in=author_ids, books__isnull=True).delete()
    for storage, name in covers:
        transaction.on_commit(lambda storage=storage, name=name: storage.delete(name))


def hand_over_own_books(user):
    """Pass a leaving user's manual books to someone who still uses them.

    Without an owner a manual book would turn into a shared one that everybody can see.
    """
    for book in Book.objects.filter(created_by=user):
        record = book.user_books.exclude(user=user).order_by("pk").first()
        reading = book.clubreading_set.select_related("club").order_by("pk").first()
        suggestion = book.suggestion_set.exclude(suggested_by=user).order_by("pk").first()
        if record:
            heir = record.user_id
        elif reading:
            heir = reading.club.owner_id
        elif suggestion:
            heir = suggestion.suggested_by_id
        else:
            continue
        if book.isbn13 and Book.objects.filter(created_by=heir, isbn13=book.isbn13).exists():
            book.isbn13 = None
        book.created_by_id = heir
        book.save(update_fields=["created_by", "isbn13", "updated_at"])


# --- search and import ------------------------------------------------------


def check_search_limit(user):
    for seconds, limit in ((60, SEARCHES_PER_MINUTE), (60 * 60 * 24, SEARCHES_PER_DAY)):
        key = f"book-search:{user.pk}:{seconds}:{int(time.time() // seconds)}"
        # Not cache.incr(): the database backend would reset the expiry to its default.
        count = cache.get(key, 0) + 1
        cache.set(key, count, seconds)
        if count > limit:
            raise SearchLimit(gettext("Çok fazla arama yaptın. Biraz sonra tekrar dene."))


def _result_key(source, source_id):
    return f"book-result:{hashlib.sha256(f'{source}:{source_id}'.encode()).hexdigest()}"


def cached_search(client, query, isbn="", language=""):
    """Search one source, reusing a recent identical answer."""
    raw = json.dumps([client.NAME, normalize(query), isbn, language])
    key = f"book-search-cache:{hashlib.sha256(raw.encode()).hexdigest()}"
    books = cache.get(key)
    if books is None:
        books = client.search(query, isbn=isbn or None, language=language)
        cache.set(key, books, RESULT_TTL)
    # Remember each result so that a chosen one is read back here, never from the form.
    for book in books:
        cache.set(_result_key(book.source, book.source_id), book, RESULT_TTL)
    return books


def _local_search(user, query, isbn, language):
    books = Book.objects.visible_to(user).prefetch_related("authors")
    if isbn:
        books = books.filter(isbn13=isbn)
    else:
        books = books.filter(search_text__contains=normalize(query))
        if language:
            books = books.filter(language=language)
    return list(books.order_by("title_key", "pk")[:10])


def search_books(user, query, language=""):
    """Local catalog first, then Google Books, then Open Library."""
    isbn = parse_isbn(query)
    results = SearchResults(isbn=isbn, local=_local_search(user, query, isbn, language))
    if isbn and results.local:
        return results
    check_search_limit(user)
    known_isbns = {book.isbn13 for book in results.local if book.isbn13}
    known_ids = {(book.source, book.source_id) for book in results.local if book.source_id}
    for client in (google_books, open_library):
        try:
            books = cached_search(client, query, isbn, language)
        except SourceError as error:
            results.errors.append(str(error))
            continue
        books = [
            book for book in books
            if book.isbn13 not in known_isbns and (book.source, book.source_id) not in known_ids
        ]
        if books:
            results.external, results.source_name = books, client.NAME
            break
    return results


def cached_result(source, source_id):
    return cache.get(_result_key(source, source_id))


def import_book(data):
    """Return the shared catalog entry for an external result, creating it if needed."""
    shared = Book.objects.filter(created_by__isnull=True)
    book = shared.filter(source=data.source, source_id=data.source_id).first()
    if book is None and data.isbn13:
        book = shared.filter(isbn13=data.isbn13).first()
    if book:
        return book

    def limited(value, name):
        return (value or "")[: Book._meta.get_field(name).max_length]

    try:
        return create_book(
            title=limited(data.title, "title"),
            author_names=[name[:200] for name in data.authors],
            genres=Genre.objects.filter(slug__in=map_categories(data.categories)),
            subtitle=limited(data.subtitle, "subtitle"),
            isbn13=data.isbn13 if data.isbn13 and len(data.isbn13) == 13 else None,
            isbn10=limited(data.isbn10, "isbn10"),
            publisher=limited(data.publisher, "publisher"),
            published_year=data.published_year,
            page_count=data.page_count,
            language=limited(data.language, "language"),
            description=data.description,
            cover_url=data.cover_url if len(data.cover_url) <= 500 else "",
            source=data.source,
            source_id=limited(data.source_id, "source_id"),
        )
    except IntegrityError:
        # Another request added the same book in the meantime.
        return shared.get(source=data.source, source_id=data.source_id)
