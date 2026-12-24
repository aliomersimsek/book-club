def normalize(value):
    """Fold case for search, treating Turkish dotted and dotless i alike."""
    folded = (value or "").replace("İ", "i").casefold().replace("ı", "i")
    return " ".join(folded.split())
