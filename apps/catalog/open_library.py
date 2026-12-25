"""Open Library search client."""

from urllib.parse import urlencode

from django.conf import settings

from .external import MAX_RESULTS, ExternalBook, get_json, year_from
from .isbn import clean, is_valid_isbn10, is_valid_isbn13

NAME = "Open Library"
URL = "https://openlibrary.org/search.json"
FIELDS = (
    "key,title,subtitle,author_name,first_publish_year,cover_i,subject,language,"
    "number_of_pages_median,editions,editions.key,editions.title,editions.isbn,"
    "editions.publisher,editions.publish_date,editions.language,editions.cover_i"
)
LANGUAGES = {"tur": "tr", "eng": "en", "ger": "de", "fre": "fr", "spa": "es", "rus": "ru"}
LANGUAGE_CODES = {short: long for long, short in LANGUAGES.items()}


def _user_agent():
    # Identifies the application, never a person. Header values must be ASCII.
    return f"Kitaplik-app ({settings.SITE_URL})".encode("ascii", "ignore").decode()


def _parse(doc, isbn):
    edition = next(iter((doc.get("editions") or {}).get("docs", [])), {})
    title = (edition.get("title") or doc.get("title") or "").strip()
    key = edition.get("key") or doc.get("key")
    if not title or not key:
        return None
    codes = [clean(code) for code in edition.get("isbn", [])]
    isbn13 = isbn or next((code for code in codes if is_valid_isbn13(code)), None)
    isbn10 = next((code for code in codes if is_valid_isbn10(code)), "")
    languages = edition.get("language") or doc.get("language") or []
    cover = edition.get("cover_i") or doc.get("cover_i")
    return ExternalBook(
        source="openlibrary",
        source_id=key,
        title=title,
        subtitle=doc.get("subtitle", ""),
        authors=doc.get("author_name", []),
        isbn13=isbn13,
        isbn10=isbn10,
        publisher=next(iter(edition.get("publisher", [])), ""),
        published_year=year_from(next(iter(edition.get("publish_date", [])), None))
        or doc.get("first_publish_year"),
        page_count=doc.get("number_of_pages_median") or None,
        # A work lists every translation; only an unambiguous value is kept.
        language=LANGUAGES.get(languages[0], "") if len(languages) == 1 else "",
        cover_url=f"https://covers.openlibrary.org/b/id/{int(cover)}-M.jpg" if cover else "",
        categories=doc.get("subject", [])[:20],
        info_url=f"https://openlibrary.org{key}",
    )


def search(query, *, isbn=None, language=""):
    text = f"isbn:{isbn}" if isbn else query
    if language in LANGUAGE_CODES:
        text = f"{text} language:{LANGUAGE_CODES[language]}"
    params = {"q": text, "limit": MAX_RESULTS, "fields": FIELDS}
    data = get_json(
        f"{URL}?{urlencode(params)}", source_name=NAME, headers={"User-Agent": _user_agent()}
    )
    return [book for book in (_parse(doc, isbn) for doc in data.get("docs", [])) if book]
