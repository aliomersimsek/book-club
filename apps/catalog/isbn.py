import re

from django.utils.translation import gettext


def clean(value):
    return "".join(ch for ch in (value or "").upper() if ch.isdigit() or ch == "X")


def is_valid_isbn10(code):
    if len(code) != 10 or not code[:9].isdigit():
        return False
    digits = [int(ch) for ch in code[:9]] + [10 if code[9] == "X" else int(code[9])]
    return sum((10 - i) * d for i, d in enumerate(digits)) % 11 == 0


def is_valid_isbn13(code):
    if len(code) != 13 or not code.isdigit() or not code.startswith(("978", "979")):
        return False
    return sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(code)) % 10 == 0


def to_isbn13(value):
    """Return (isbn13, isbn10) or raise ValueError."""
    code = clean(value)
    if is_valid_isbn13(code):
        return code, ""
    if is_valid_isbn10(code):
        body = "978" + code[:9]
        total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body))
        return body + str((10 - total % 10) % 10), code
    raise ValueError(gettext("Geçersiz ISBN."))


def extract_isbn(text):
    """ISBN-13 found in a barcode or QR payload, else "". Only reads the text, opens no link."""
    text = (text or "").strip()
    bare = re.sub(r"(?i)^isbn(-1[03])?:?\s*", "", text)
    if re.fullmatch(r"[\d\- ]{9,20}[\dXx]", bare):
        candidates = [bare]
    else:
        candidates = re.findall(r"(?<!\d)97[89](?:[- ]?\d){10}(?!\d)", text)
        # Ten loose digits could be any identifier, so an ISBN-10 needs the label.
        candidates += re.findall(r"(?i)isbn(?:-10)?\D{0,3}((?:\d[- ]?){9}[\dXx])(?![\d-])", text)
    for candidate in candidates:
        try:
            return to_isbn13(candidate)[0]
        except ValueError:
            continue
    return ""
