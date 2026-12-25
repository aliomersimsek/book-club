from django.utils.translation import gettext_noop

GENRES = [
    ("roman", gettext_noop("Roman")),
    ("oyku", gettext_noop("Öykü")),
    ("bilim-kurgu", gettext_noop("Bilim Kurgu")),
    ("fantastik", gettext_noop("Fantastik")),
    ("polisiye", gettext_noop("Polisiye")),
    ("gerilim", gettext_noop("Gerilim")),
    ("korku", gettext_noop("Korku")),
    ("klasik", gettext_noop("Klasik")),
    ("tarih", gettext_noop("Tarih")),
    ("biyografi", gettext_noop("Biyografi")),
    ("psikoloji", gettext_noop("Psikoloji")),
    ("felsefe", gettext_noop("Felsefe")),
    ("kisisel-gelisim", gettext_noop("Kişisel Gelişim")),
    ("siir", gettext_noop("Şiir")),
    ("cocuk", gettext_noop("Çocuk")),
    ("genclik", gettext_noop("Gençlik")),
    ("bilim", gettext_noop("Bilim")),
    ("toplum-siyaset", gettext_noop("Toplum ve Siyaset")),
    ("is-ekonomi", gettext_noop("İş ve Ekonomi")),
    ("diger", gettext_noop("Diğer")),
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
    fiction = "fiction" in text.replace("nonfiction", " ").replace(
        "non-fiction", " "
    )
    if fiction and not {"bilim-kurgu", "fantastik", "polisiye", "oyku"} & set(found):
        found.insert(0, "roman")
    # Novels often carry loose subjects such as "science"; do not call them popular science.
    if "bilim-kurgu" in found and "bilim" in found:
        found.remove("bilim")
    return found[:MAX_GENRES] or ["diger"]
