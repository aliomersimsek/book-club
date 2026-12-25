import io
from datetime import UTC, datetime, timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.accounts.services import delete_account
from apps.catalog import google_books, open_library, services
from apps.catalog.external import ExternalBook, SourceError
from apps.catalog.models import Book
from apps.library import services as library
from apps.library.models import UserBook

ISBN = "9780441013593"


@pytest.fixture
def user(db, client):
    user = User.objects.create_user("okur", "okur@example.com", "test-parola-123")
    client.force_login(user)
    return user


@pytest.fixture
def other(db):
    return User.objects.create_user("diger", "diger@example.com", "test-parola-123")


def external(**extra):
    data = {"source": "google", "source_id": "g1", "title": "Dune", "authors": ["Frank Herbert"],
            "isbn13": ISBN, "page_count": 600, "categories": ["Science Fiction"]}
    return ExternalBook(**{**data, **extra})


@pytest.fixture
def sources(monkeypatch):
    """Fake both sources; set a value to a list of books or to an exception."""
    state = {"google": [], "openlibrary": [], "calls": []}

    def fake(name):
        def search(query, *, isbn=None, language=""):
            state["calls"].append(name)
            if isinstance(state[name], Exception):
                raise state[name]
            return state[name]
        return search

    monkeypatch.setattr(google_books, "search", fake("google"))
    monkeypatch.setattr(open_library, "search", fake("openlibrary"))
    return state


def pick(client, source="google", source_id="g1", status="want"):
    data = {"source": source, "source_id": source_id, "status": status}
    return client.post(reverse("pick_book"), data)


def find(client, query):
    return client.get(reverse("search_books"), {"q": query}).content.decode()


def test_search_then_add_creates_one_shared_book(client, user, other, sources):
    sources["google"] = [external()]
    assert "Google Books sonuçları" in find(client, "dune")
    pick(client)
    pick(client)
    book = Book.objects.get()
    assert book.created_by is None
    assert [g.slug for g in book.genres.all()] == ["bilim-kurgu"]
    assert UserBook.objects.count() == 1

    client.force_login(other)
    assert "Katalogda" in find(client, "dune")
    pick(client)
    assert Book.objects.count() == 1 and UserBook.objects.count() == 2


def test_falls_back_to_open_library_when_google_fails(client, user, sources):
    sources["google"] = SourceError("Google Books şu an yanıt vermiyor.")
    sources["openlibrary"] = [external(source="openlibrary", source_id="/books/OL1M")]
    page = find(client, "dune")
    assert "Google Books şu an yanıt vermiyor." in page and "Open Library sonuçları" in page


def test_both_sources_down_still_offers_manual_entry_with_isbn(client, user, sources):
    sources["google"] = sources["openlibrary"] = SourceError("Kaynak yanıt vermiyor.")
    page = find(client, "978-0441013593")
    assert f"?isbn={ISBN}" in page
    form = client.get(reverse("add_book"), {"isbn": ISBN}).content.decode()
    assert f'value="{ISBN}"' in form


def test_isbn_found_locally_asks_no_source(client, user, sources):
    services.create_book(title="Dune", author_names=["Frank Herbert"], isbn13=ISBN)
    assert "Katalogda" in find(client, ISBN)
    assert sources["calls"] == []


def test_form_data_cannot_invent_a_result(client, user, sources):
    pick(client, source_id="never-searched")
    assert not Book.objects.exists()


def test_manual_books_are_private(client, user, other, sources):
    item, _ = library.add_book(
        other, status="want", title="Gizli Defter", author_names=["Biri"], isbn13=ISBN
    )
    assert "Gizli Defter" not in find(client, "gizli defter")
    assert "Gizli Defter" not in find(client, ISBN)
    assert pick(client, "local", str(item.book_id)).status_code == 404
    mine, created = library.add_book(
        user, status="want", title="Benim Kaydım", author_names=["Ben"], isbn13=ISBN
    )
    assert created and mine.book_id != item.book_id


def test_manual_entry_and_search_result_are_not_shelved_twice(client, user, sources):
    library.add_book(user, status="want", title="dune", author_names=["frank herbert"])
    sources["google"] = [external()]
    find(client, "dune")
    pick(client)
    assert UserBook.objects.count() == 1


def test_search_is_rate_limited(client, user, sources, monkeypatch):
    monkeypatch.setattr(services, "SEARCHES_PER_MINUTE", 2)
    for query in ("bir", "iki"):
        find(client, query)
    assert "Çok fazla arama" in find(client, "üç kitap")


def test_private_review_is_never_shown_to_others(client, user, other):
    book = services.import_book(external())
    mine, _ = library.shelve(user, book, "want")
    theirs, _ = library.shelve(other, book, "want")
    library.set_review(theirs, "gizli düşünce", "private")
    url = reverse("book_detail", args=[mine.pk])
    for name in (url, reverse("library") + "?tab=want", reverse("home")):
        assert "gizli düşünce" not in client.get(name).content.decode()
    library.set_review(theirs, "harika kitap", "public")
    page = client.get(url).content.decode()
    assert "harika kitap" in page and "diger@example.com" not in page


def test_removing_needs_confirmation_and_keeps_shared_book(client, user):
    item, _ = library.shelve(user, services.import_book(external()), "reading")
    library.set_page(item, 10)
    url = reverse("remove_book", args=[item.pk])
    assert client.get(url).status_code == 200
    assert UserBook.objects.exists()
    client.post(url)
    assert not UserBook.objects.exists()
    assert Book.objects.count() == 1


def test_other_users_record_cannot_be_removed(client, user, other):
    item, _ = library.shelve(other, services.import_book(external()), "want")
    for method in (client.get, client.post):
        assert method(reverse("remove_book", args=[item.pk])).status_code == 404
    assert UserBook.objects.exists()


def cover():
    buffer = io.BytesIO()
    Image.new("RGB", (1600, 2400), "blue").save(buffer, "PNG")
    return SimpleUploadedFile("kapak.png", buffer.getvalue(), content_type="image/png")


def add_with_cover(client):
    client.post(reverse("add_book"), {
        "title": "Kapaklı", "authors": "Biri", "status": "want", "cover": cover(),
    })
    return UserBook.objects.get()


def test_cover_is_resized_and_deleted_with_the_private_book(
    client, user, settings, django_capture_on_commit_callbacks
):
    item = add_with_cover(client)
    with Image.open(item.book.cover_file.path) as saved:
        assert max(saved.size) == 800 and saved.format == "JPEG"
    with django_capture_on_commit_callbacks(execute=True):
        client.post(reverse("remove_book", args=[item.pk]))
    assert not Book.objects.exists()
    assert not list((settings.MEDIA_ROOT / "covers").iterdir())


def test_account_deletion_removes_covers_but_not_shared_books(
    client, user, settings, django_capture_on_commit_callbacks
):
    add_with_cover(client)
    library.shelve(user, services.import_book(external()), "want")
    with django_capture_on_commit_callbacks(execute=True):
        delete_account(user)
    assert [book.title for book in Book.objects.all()] == ["Dune"]
    assert not list((settings.MEDIA_ROOT / "covers").iterdir())


def test_daily_search_counter_outlives_the_default_cache_timeout(client, user, sources):
    find(client, "bir")
    find(client, "iki")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT expires FROM django_cache WHERE cache_key LIKE %s",
            [f"%book-search:{user.pk}:86400:%"],
        )
        [expires] = cursor.fetchone()
    if isinstance(expires, str):
        expires = datetime.fromisoformat(expires)
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    assert expires > datetime.now(UTC) + timedelta(hours=23)


def test_google_attribution_appears_only_with_google_results(client, user, sources):
    sources["google"] = [external()]
    assert "google-poweredby.png" in find(client, "dune")
    sources["google"] = []
    sources["openlibrary"] = [external(source="openlibrary", source_id="/books/OL1M")]
    assert "google-poweredby.png" not in find(client, "baska kitap")
