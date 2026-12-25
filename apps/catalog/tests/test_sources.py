import pytest

from apps.catalog import google_books, open_library
from apps.catalog.external import SourceError
from apps.catalog.genres import map_categories

GOOGLE_ITEM = {"id": "abc", "volumeInfo": {
    "title": "Dune", "authors": ["Frank Herbert"], "publishedDate": "1990-09-01",
    "industryIdentifiers": [{"type": "ISBN_13", "identifier": "9780441172719"}],
    "pageCount": 896, "language": "en", "categories": ["Fiction / Science Fiction / General"],
    "imageLinks": {"thumbnail": "http://books.google.com/x.jpg"},
    "infoLink": "http://books.google.com/books?id=abc"}}


def test_google_result_is_parsed_and_uses_https(monkeypatch):
    seen = {}

    def fake(url, **kwargs):
        seen["url"] = url
        return {"items": [GOOGLE_ITEM, {"id": "no-title", "volumeInfo": {}}]}

    monkeypatch.setattr(google_books, "get_json", fake)
    [book] = google_books.search("dune", language="tr")
    assert "langRestrict=tr" in seen["url"] and "q=dune" in seen["url"]
    assert (book.isbn13, book.published_year, book.page_count) == ("9780441172719", 1990, 896)
    assert book.cover_url.startswith("https://") and book.info_url.startswith("https://")


def test_google_without_key_is_reported(settings):
    settings.GOOGLE_BOOKS_API_KEY = ""
    with pytest.raises(SourceError):
        google_books.search("dune")


def test_network_failure_becomes_a_turkish_message():
    with pytest.raises(SourceError, match="yanıt vermiyor"):
        google_books.search("dune")


def test_open_library_prefers_edition_data_and_identifies_only_the_app(monkeypatch):
    seen = {}

    def fake(url, **kwargs):
        seen.update(kwargs, url=url)
        return {"docs": [{
            "key": "/works/OL1W", "title": "Dune (work)", "author_name": ["Frank Herbert"],
            "language": ["eng", "tur"], "number_of_pages_median": 604,
            "editions": {"docs": [{
                "key": "/books/OL2M", "title": "Dune", "isbn": ["0441013597", "9780441013593"],
                "publish_date": ["2005"], "language": ["eng"], "cover_i": 7,
            }]},
        }]}

    monkeypatch.setattr(open_library, "get_json", fake)
    [book] = open_library.search("dune", language="en")
    assert (book.source_id, book.title, book.language) == ("/books/OL2M", "Dune", "en")
    assert (book.isbn13, book.isbn10) == ("9780441013593", "0441013597")
    assert "language%3Aeng" in seen["url"]
    assert "@" not in seen["headers"]["User-Agent"]


@pytest.mark.parametrize("categories,expected", [
    (["Fiction / Science Fiction / General"], ["bilim-kurgu"]),
    (["Fiction"], ["roman"]),
    (["Science fiction", "Science"], ["bilim-kurgu"]),
    (["Juvenile Fiction"], ["roman", "cocuk"]),
    (["Social Science"], ["toplum-siyaset"]),
    (["Science"], ["bilim"]),
    (["Cooking"], ["diger"]),
    ([], ["diger"]),
])
def test_category_mapping(categories, expected):
    assert map_categories(categories) == expected
