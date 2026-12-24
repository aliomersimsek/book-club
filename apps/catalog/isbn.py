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
    raise ValueError("Geçersiz ISBN.")
