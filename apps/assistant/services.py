"""Discovery without AI: catalog filters, simple suggestions and the most added books."""

from collections import Counter

from django.db.models import Count

from apps.catalog import open_library
from apps.catalog import services as catalog
from apps.catalog.external import SourceError
from apps.catalog.models import Book, Genre
from apps.catalog.text import normalize
from apps.library.models import UserBook

FILTER_LIMIT = 30
SUGGESTIONS = 5
PER_AUTHOR = 2
MIN_BOOKS = 3
MIN_READERS = 3
MOST_ADDED = 10
UNRATED = 3
LIKED = 4

# Open Library subjects for our genre slugs.
SUBJECTS = {
    "roman": "fiction", "oyku": "short stories", "bilim-kurgu": "science fiction",
    "fantastik": "fantasy", "polisiye": "detective and mystery stories", "gerilim": "thriller",
    "korku": "horror", "klasik": "classics", "tarih": "history", "biyografi": "biography",
    "psikoloji": "psychology", "felsefe": "philosophy", "kisisel-gelisim": "self-help",
    "siir": "poetry", "cocuk": "children's fiction", "genclik": "young adult fiction",
    "bilim": "popular science", "toplum-siyaset": "social science", "is-ekonomi": "business",
}


def filter_books(user, *, genre="", language="", author="", year_from=None, year_to=None,
                 max_pages=None):
    """Books in the catalog matching every given filter. A missing value never matches."""
    books = Book.objects.visible_to(user).prefetch_related("authors")
    if genre:
        books = books.filter(genres__slug=genre)
    if language:
        books = books.filter(language=language)
    if year_from:
        books = books.filter(published_year__gte=year_from)
    if year_to:
        books = books.filter(published_year__lte=year_to)
    if max_pages:
        books = books.filter(page_count__lte=max_pages)
    books = books.order_by("title_key", "pk")
    wanted = normalize(author)
    if not wanted:
        return list(books[:FILTER_LIMIT])
    # Matched in Python so that Turkish letters fold the same way as in search.
    matches = (b for b in books if any(wanted in normalize(a.name) for a in b.authors.all()))
    return [book for book, _ in zip(matches, range(FILTER_LIMIT), strict=False)]


def library_of(user):
    return list(
        UserBook.objects.filter(user=user)
        .select_related("book")
        .prefetch_related("book__authors", "book__genres")
    )


def _taste(items, mode, chosen):
    """Return ({author: (score, best rating)}, genre slugs by weight)."""
    authors, genres = {}, Counter()
    if chosen:
        return authors, list(chosen)
    for item in items:
        if mode == "read":
            if item.status != UserBook.Status.FINISHED:
                continue
            weight = item.rating or UNRATED
            if item.rating and item.rating < LIKED:
                continue
            for author in item.book.authors.all():
                score, best = authors.get(author.name, (0, 0))
                authors[author.name] = (score + weight, max(best, item.rating or 0))
        else:
            weight = 1
        for genre in item.book.genres.all():
            if genre.slug != "diger":
                genres[genre.slug] += weight
    return authors, [slug for slug, _ in genres.most_common(3)]


class _Picker:
    """Collect at most SUGGESTIONS books the reader does not already have."""

    def __init__(self, items):
        self.titles = {item.book.title_key for item in items}
        self.isbns = {item.book.isbn13 for item in items if item.book.isbn13}
        self.per_author = Counter()
        self.picks = []

    @property
    def full(self):
        return len(self.picks) >= SUGGESTIONS

    def add(self, *, title, isbn13, author, **pick):
        key = normalize(title)
        author_key = normalize(author.split(",")[0])
        if (self.full or key in self.titles or (isbn13 and isbn13 in self.isbns)
                or (author_key and self.per_author[author_key] >= PER_AUTHOR)):
            return
        self.titles.add(key)
        self.per_author[author_key] += 1
        self.picks.append(pick)


def _add_from_catalog(picker, filters, reason):
    books = Book.objects.filter(created_by__isnull=True, **filters).prefetch_related("authors")
    for book in books.annotate(readers=Count("user_books")).order_by("-readers", "title_key")[:30]:
        picker.add(
            title=book.title, isbn13=book.isbn13, author=book.author_names,
            book=book, source="local", source_id=book.pk, authors=book.author_names,
            cover=book.cover, info_url="", reason=reason,
        )


def _add_from_open_library(picker, query, language, reason):
    for book in catalog.cached_search(open_library, query, language=language):
        picker.add(
            title=book.title, isbn13=book.isbn13, author=", ".join(book.authors),
            book=book, source=book.source, source_id=book.source_id,
            authors=", ".join(book.authors), cover=book.cover_url, info_url=book.info_url,
            reason=reason,
        )


def suggest(user, mode, chosen=()):
    """Return (picks, errors). Only author or genre names are sent to Open Library."""
    items = library_of(user)
    chosen = [slug for slug in chosen if slug in SUBJECTS] if len(items) < MIN_BOOKS else []
    authors, genres = _taste(items, mode, chosen)
    names = dict(Genre.objects.values_list("slug", "name_tr"))
    languages = Counter(item.book.language for item in items if item.book.language)
    language = languages.most_common(1)[0][0] if languages else ""

    wanted = []  # (catalog filters, Open Library query, reason)
    for name, (_, best) in sorted(authors.items(), key=lambda a: (-a[1][0], a[0]))[:2]:
        reason = f"{name}: bu yazara {best} puan verdin." if best else f"{name} okudun."
        clean = name.replace('"', " ")
        wanted.append(({"authors__name": name}, f'author:"{clean}"', reason))
    for slug in genres:
        if chosen:
            reason = f"{names[slug]} türünü seçtin."
        elif mode == "read":
            reason = f"Beğendiğin kitaplarda {names[slug]} öne çıkıyor."
        else:
            reason = f"Kütüphanende {names[slug]} öne çıkıyor."
        wanted.append(({"genres__slug": slug}, f'subject:"{SUBJECTS[slug]}"', reason))

    picker = _Picker(items)
    errors = []
    calls = []

    def ask(query, reason):
        # At most two outside requests per click; none after a failure.
        if picker.full or errors or len(calls) >= 2:
            return
        if not calls:
            catalog.check_search_limit(user)
        calls.append(query)
        try:
            _add_from_open_library(picker, query, language, reason)
        except SourceError as error:
            errors.append(str(error))

    # Favourite authors first, from the catalog and then outside; genres fill the rest.
    for filters, query, reason in wanted:
        _add_from_catalog(picker, filters, reason)
        if "authors__name" in filters:
            ask(query, reason)
    for filters, query, reason in wanted:
        if "genres__slug" in filters:
            ask(query, reason)
    return picker.picks, errors


def most_added():
    """Shared books on several shelves. No names, no manual entries, no small groups."""
    return list(
        Book.objects.filter(created_by__isnull=True)
        .annotate(readers=Count("user_books"))
        .filter(readers__gte=MIN_READERS)
        .prefetch_related("authors")
        .order_by("-readers", "title_key")[:MOST_ADDED]
    )
