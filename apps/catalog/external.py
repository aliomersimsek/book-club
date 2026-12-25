"""Shared pieces of the external book source clients."""

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from django.utils.translation import gettext

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 8
MAX_RESULTS = 10


class SourceError(Exception):
    """A source could not be used. The message is safe to show to the user."""


@dataclass
class ExternalBook:
    source: str
    source_id: str
    title: str
    subtitle: str = ""
    authors: list[str] = field(default_factory=list)
    isbn13: str | None = None
    isbn10: str = ""
    publisher: str = ""
    published_year: int | None = None
    page_count: int | None = None
    language: str = ""
    description: str = ""
    cover_url: str = ""
    categories: list[str] = field(default_factory=list)
    info_url: str = ""


def get_json(url, *, source_name, headers=None):
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        # Never log the URL: it can carry an API key.
        logger.warning("%s answered HTTP %s", source_name, error.code)
    except (OSError, ValueError) as error:
        logger.warning("%s request failed: %s", source_name, type(error).__name__)
    raise SourceError(gettext("%(source)s şu an yanıt vermiyor.") % {"source": source_name})


def year_from(value):
    digits = "".join(ch if ch.isdigit() else " " for ch in str(value or "")).split()
    return next((int(part) for part in digits if len(part) == 4), None)
