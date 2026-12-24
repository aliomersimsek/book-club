from django.db import transaction
from django.db.models import Q

from .models import Author, Book
from .text import normalize


def split_authors(value):
    names = [" ".join(name.split()) for name in (value or "").split(",")]
    return list(dict.fromkeys(name for name in names if name))


def find_existing(user, title, author_names, isbn13=None):
    """Match by ISBN, else by title and authors among shared books and the user's own."""
    if isbn13:
        return Book.objects.filter(isbn13=isbn13).first()
    wanted = {normalize(name) for name in author_names}
    candidates = Book.objects.filter(
        Q(created_by=user) | Q(created_by__isnull=True), title_key=normalize(title)
    ).prefetch_related("authors")
    for book in candidates:
        if {normalize(author.name) for author in book.authors.all()} == wanted:
            return book
    return None


@transaction.atomic
def create_book(*, title, author_names, genres=(), created_by=None, **fields):
    book = Book.objects.create(title=title, created_by=created_by, **fields)
    book.authors.set([Author.objects.get_or_create(name=name)[0] for name in author_names])
    book.genres.set(genres)
    book.refresh_search_text()
    return book
