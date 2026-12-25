"""Google Books API v1 client."""

from urllib.parse import urlencode

from django.conf import settings
from django.utils.translation import gettext

from .external import MAX_RESULTS, ExternalBook, SourceError, get_json, year_from

NAME = "Google Books"
URL = "https://www.googleapis.com/books/v1/volumes"


def _https(url):
    return url.replace("http://", "https://", 1) if url else ""


def _parse(item):
    info = item.get("volumeInfo") or {}
    title = (info.get("title") or "").strip()
    if not title or not item.get("id"):
        return None
    identifiers = {
        entry.get("type"): entry.get("identifier", "")
        for entry in info.get("industryIdentifiers", [])
    }
    return ExternalBook(
        source="google",
        source_id=item["id"],
        title=title,
        subtitle=info.get("subtitle", ""),
        authors=info.get("authors", []),
        isbn13=identifiers.get("ISBN_13") or None,
        isbn10=identifiers.get("ISBN_10", ""),
        publisher=info.get("publisher", ""),
        published_year=year_from(info.get("publishedDate")),
        page_count=info.get("pageCount") or None,
        language=info.get("language", ""),
        description=info.get("description", ""),
        cover_url=_https((info.get("imageLinks") or {}).get("thumbnail", "")),
        categories=info.get("categories", []),
        info_url=_https(info.get("infoLink", "")),
    )


def search(query, *, isbn=None, language=""):
    if not settings.GOOGLE_BOOKS_API_KEY:
        raise SourceError(gettext("%(source)s henüz yapılandırılmadı.") % {"source": NAME})
    params = {
        "q": f"isbn:{isbn}" if isbn else query,
        "maxResults": MAX_RESULTS,
        "printType": "books",
        "key": settings.GOOGLE_BOOKS_API_KEY,
    }
    if language:
        params["langRestrict"] = language
    data = get_json(f"{URL}?{urlencode(params)}", source_name=NAME)
    # Keep Google's order; its terms do not allow reordering results.
    return [book for book in map(_parse, data.get("items", [])) if book]
