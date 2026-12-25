import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.assistant import services
from apps.catalog import google_books, open_library
from apps.catalog import services as catalog
from apps.catalog.external import ExternalBook, SourceError
from apps.catalog.models import Genre
from apps.library import services as library


@pytest.fixture
def user(db, client):
    user = User.objects.create_user("okur", "okur@example.com", "test-parola-123")
    client.force_login(user)
    return user


def reader(name):
    return User.objects.create_user(name, f"{name}@example.com", "test-parola-123")


def book(title, author="Yazar", genre="bilim-kurgu", **fields):
    fields.setdefault("language", "tr")
    return catalog.create_book(
        title=title, author_names=[author], genres=Genre.objects.filter(slug=genre), **fields
    )


@pytest.fixture(autouse=True)
def google_state(monkeypatch):
    state = {"books": [], "queries": []}

    def search(query, *, isbn=None, language=""):
        state["queries"].append((query, language))
        if isinstance(state["books"], Exception):
            raise state["books"]
        return state["books"]

    monkeypatch.setattr(google_books, "search", search)
    return state


@pytest.fixture
def open_library_books(monkeypatch):
    state = {"books": [], "queries": []}

    def search(query, *, isbn=None, language=""):
        state["queries"].append(query)
        if isinstance(state["books"], Exception):
            raise state["books"]
        return state["books"]

    monkeypatch.setattr(open_library, "search", search)
    return state


def test_filter_returns_only_matching_books(client, user):
    book("Kısa", page_count=200, published_year=1990)
    book("Uzun", page_count=900, published_year=1990)
    book("Yabancı", page_count=200, language="en")
    book("Sayfasız")
    book("Roman", genre="roman", page_count=100)
    found = services.filter_books(user, genre="bilim-kurgu", language="tr", max_pages=300)
    assert [b.title for b in found] == ["Kısa"]
    page = client.get(reverse("discover"), {
        "ara": "1", "genre": "bilim-kurgu", "language": "tr", "max_pages": "300",
    }).content.decode()
    assert "Kısa" in page and "Uzun" not in page


def test_author_filter_folds_turkish_letters_and_hides_others_manual_books(user):
    book("Ortak", author="Sabahattin Ali")
    book("Başkasının", author="Sabahattin Ali", created_by=reader("diger"))
    assert [b.title for b in services.filter_books(user, author="SABAHATTİN")] == ["Ortak"]


def test_suggestions_follow_ratings_and_skip_owned_books(user, open_library_books):
    owned = [book(title, author="Ayşe Yazar") for title in ("Bir", "İki", "Üç")]
    for item in owned:
        user_book, _ = library.shelve(user, item, "finished")
        library.set_rating(user_book, 5)
    book("Dört", author="Ayşe Yazar")
    open_library_books["books"] = [
        ExternalBook(source="openlibrary", source_id="/books/OL1M", title="Bir"),
        ExternalBook(source="openlibrary", source_id="/books/OL2M", title="Beş"),
    ]
    picks, errors = services.suggest(user, "read")
    titles = [pick["book"].title for pick in picks]
    assert titles == ["Dört", "Beş"] and not errors
    assert "5 puan" in picks[0]["reason"]
    assert all("okur" not in query for query in open_library_books["queries"])


def test_favourite_author_comes_before_genre_matches(user, open_library_books):
    for title in ("Bir", "İki", "Üç"):
        user_book, _ = library.shelve(user, book(title, author="Ayşe Yazar"), "finished")
        library.set_rating(user_book, 5)
    for index in range(6):
        book(f"Başka {index}", author=f"Yazar {index}")
    open_library_books["books"] = [
        ExternalBook(source="openlibrary", source_id="/books/OL3M", title="Yeni",
                     authors=["Ayşe Yazar"])
    ]
    picks, _ = services.suggest(user, "read")
    assert picks[0]["book"].title == "Yeni" and len(picks) == services.SUGGESTIONS


def test_source_failure_keeps_catalog_suggestions(client, user, open_library_books):
    book("Katalogdan")
    open_library_books["books"] = SourceError("Open Library şu an yanıt vermiyor.")
    page = client.get(
        reverse("discover"), {"mode": "library", "tur": "bilim-kurgu"}
    ).content.decode()
    assert "Katalogdan" in page and "yanıt vermiyor" in page


def test_new_reader_is_asked_for_genres(client, user, open_library_books):
    page = client.get(reverse("discover"), {"mode": "library"}).content.decode()
    assert "Önce en az bir tür seç." in page
    assert not open_library_books["queries"]


def test_a_suggestion_can_be_added(client, user, open_library_books):
    open_library_books["books"] = [
        ExternalBook(source="openlibrary", source_id="/books/OL9M", title="Öneri")
    ]
    client.get(reverse("discover"), {"mode": "library", "tur": "bilim-kurgu"})
    client.post(reverse("pick_book"), {
        "source": "openlibrary", "source_id": "/books/OL9M", "status": "want",
    })
    assert [item.book.title for item in services.library_of(user)] == ["Öneri"]


def test_most_added_needs_three_readers_and_skips_manual_books(client, user):
    popular, rare = book("Popüler"), book("Seyrek")
    owner = reader("sahip")
    manual = book("Elle", created_by=owner)
    readers = [reader(f"u{i}") for i in range(3)]
    for person in readers:
        library.shelve(person, popular, "want")
        library.shelve(person, manual, "want")
    library.shelve(readers[0], rare, "want")
    assert [b.title for b in services.most_added()] == ["Popüler"]
    page = client.get(reverse("discover")).content.decode()
    assert "Popüler" in page and "u1" not in page.split("En çok eklenenler")[1]


def test_discover_requires_login(client, db):
    assert reverse("account_login") in client.get(reverse("discover")).url


def filter_page(client, **params):
    return client.get(reverse("discover"), {"ara": "1", **params}).content.decode()


def test_filter_also_searches_open_library(client, user, open_library_books):
    open_library_books["books"] = [
        ExternalBook(source="openlibrary", source_id="/books/OL5M", title="Dışarıdan")
    ]
    page = filter_page(client, genre="polisiye", max_pages="500", year_from="2000")
    assert "Dışarıdan" in page
    assert open_library_books["queries"] == [
        'subject:"detective and mystery stories" first_publish_year:[2000 TO *] '
        "number_of_pages_median:[1 TO 500]"
    ]


def test_filter_without_genre_or_author_stays_local(client, user, open_library_books):
    assert "bir tür veya yazar seç" in filter_page(client, max_pages="300")
    assert not open_library_books["queries"]


def test_filter_survives_source_failure(client, user, open_library_books):
    book("Katalogdan", genre="polisiye", page_count=100)
    open_library_books["books"] = SourceError("Open Library şu an yanıt vermiyor.")
    page = filter_page(client, genre="polisiye")
    assert "Katalogdan" in page and "yanıt vermiyor" in page


def test_google_results_are_listed_unfiltered_with_attribution(
    client, user, open_library_books, google_state
):
    google_state["books"] = [
        ExternalBook(source="google", source_id="g1", title="Uzun Polisiye", page_count=900)
    ]
    page = filter_page(client, genre="polisiye", language="tr", max_pages="100")
    assert "Uzun Polisiye" in page and "google-poweredby.png" in page
    assert google_state["queries"] == [("polisiye roman", "tr")]
    filter_page(client, genre="polisiye", author="Christie")
    assert google_state["queries"][-1] == (
        'subject:"detective and mystery stories" inauthor:"Christie"', ""
    )


def test_one_source_failing_keeps_the_other(client, user, open_library_books, google_state):
    open_library_books["books"] = SourceError("Open Library şu an yanıt vermiyor.")
    google_state["books"] = [ExternalBook(source="google", source_id="g2", title="Ayakta")]
    page = filter_page(client, genre="korku")
    assert "Ayakta" in page and "yanıt vermiyor" in page
