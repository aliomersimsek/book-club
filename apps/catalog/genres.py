GENRES = [
    ("roman", "Roman"),
    ("oyku", "Öykü"),
    ("bilim-kurgu", "Bilim Kurgu"),
    ("fantastik", "Fantastik"),
    ("polisiye", "Polisiye"),
    ("gerilim", "Gerilim"),
    ("korku", "Korku"),
    ("klasik", "Klasik"),
    ("tarih", "Tarih"),
    ("biyografi", "Biyografi"),
    ("psikoloji", "Psikoloji"),
    ("felsefe", "Felsefe"),
    ("kisisel-gelisim", "Kişisel Gelişim"),
    ("siir", "Şiir"),
    ("cocuk", "Çocuk"),
    ("genclik", "Gençlik"),
    ("bilim", "Bilim"),
    ("toplum-siyaset", "Toplum ve Siyaset"),
    ("is-ekonomi", "İş ve Ekonomi"),
    ("diger", "Diğer"),
]


# Source categories are free text. Longer phrases come first and are consumed once matched,
# so "science fiction" does not also count as "science" or plain fiction.
KEYWORDS = [
    ("science fiction", "bilim-kurgu"),
    ("social science", "toplum-siyaset"),
    ("political", "toplum-siyaset"),
    ("short stor", "oyku"),
    ("self-help", "kisisel-gelisim"),
    ("young adult", "genclik"),
    ("juvenile", "cocuk"),
    ("children", "cocuk"),
    ("fantasy", "fantastik"),
    ("detective", "polisiye"),
    ("mystery", "polisiye"),
    ("thriller", "gerilim"),
    ("horror", "korku"),
    ("classic", "klasik"),
    ("poetry", "siir"),
    ("biography", "biyografi"),
    ("autobiography", "biyografi"),
    ("history", "tarih"),
    ("psychology", "psikoloji"),
    ("philosophy", "felsefe"),
    ("business", "is-ekonomi"),
    ("economics", "is-ekonomi"),
    ("science", "bilim"),
]
MAX_GENRES = 3


def map_categories(categories):
    """Return up to MAX_GENRES genre slugs for source categories, or ["diger"]."""
    text = " | ".join(categories).casefold()
    found = []
    for phrase, slug in KEYWORDS:
        if phrase in text:
            text = text.replace(phrase, " ")
            if slug not in found:
                found.append(slug)
    fiction = "fiction" in text.replace("nonfiction", " ").replace("non-fiction", " ")
    if fiction and not {"bilim-kurgu", "fantastik", "polisiye", "oyku"} & set(found):
        found.insert(0, "roman")
    # Novels often carry loose subjects such as "science"; do not call them popular science.
    if "bilim-kurgu" in found and "bilim" in found:
        found.remove("bilim")
    return found[:MAX_GENRES] or ["diger"]
