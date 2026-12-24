"""Static examples shown until statistics and badges are built in phase 7."""

YEARS = {
    2026: {"books": 18, "pages": 5240, "average_rating": "4,1", "average_length": 291,
           "completion": 86, "streak": 9, "goal": 24, "unknown_month": 1,
           "monthly": [2, 1, 1, 2, 1, 2, 1, 2, 1, 2, 1, 1],
           "genres": [("Roman", 8), ("Bilim Kurgu", 4), ("Tarih", 3), ("Diğer", 3)],
           "authors": [("Sabahattin Ali", 3), ("Ursula K. Le Guin", 2), ("Orhan Pamuk", 2)],
           "ratings": [(5, 7), (4, 6), (3, 4), (2, 1), (1, 0)]},
    2025: {"books": 11, "pages": 3105, "average_rating": "3,9", "average_length": 282,
           "completion": 79, "streak": 5, "goal": 15, "unknown_month": 0,
           "monthly": [1, 1, 0, 1, 1, 1, 0, 2, 1, 1, 1, 1],
           "genres": [("Roman", 6), ("Polisiye", 3), ("Felsefe", 2)],
           "authors": [("Ahmet Ümit", 2), ("Albert Camus", 2)],
           "ratings": [(5, 3), (4, 5), (3, 2), (2, 1), (1, 0)]},
}

BADGES = [
    {"name": "İlk Sayfa", "condition": "1 kitap bitir", "earned": True, "progress": "1 / 1"},
    {"name": "Kitap Kurdu I", "condition": "10 kitap bitir", "earned": True, "progress": "10 / 10"},
    {"name": "Seri Okur I", "condition": "7 gün üst üste ilerleme gir", "earned": True,
     "progress": "7 / 7"},
    {"name": "Kitap Kurdu II", "condition": "50 kitap bitir", "earned": False,
     "progress": "29 / 50"},
    {"name": "Kaşif", "condition": "5 farklı türde kitap bitir", "earned": False,
     "progress": "4 / 5"},
    {"name": "Takım Oyuncusu", "condition": "3 kulüp kitabını bitir", "earned": False,
     "progress": "1 / 3"},
]
