"""Static examples shown until clubs are built in phases 5 and 6."""

CLUB = {"name": "Salı Akşamı Okurları", "description": "Ayda bir kitap, bir buluşma.",
        "book": "Tutunamayanlar", "author": "Oğuz Atay", "target": "3 hafta sonra"}

MEMBERS = [
    {"name": "Ayşe", "initial": "A", "role": "Sahip", "percent": 72, "state": ""},
    {"name": "Mehmet", "initial": "M", "role": "Üye", "percent": 35, "state": ""},
    {"name": "Zeynep", "initial": "Z", "role": "Üye", "percent": None, "state": "Henüz başlamadı"},
    {"name": "Can", "initial": "C", "role": "Üye", "percent": None, "state": "Yarım bıraktı"},
]

MEETING = {
    "club": CLUB["name"],
    "days_left": 12,
    "when": "Salı, 19.30",
    "where": "Kadıköy, sahildeki kafe",
    "message": "Günde 18 sayfayla toplantıya yetişirsin.",
}

SUGGESTIONS = [
    {"title": "Saatleri Ayarlama Enstitüsü", "by": "Mehmet", "note": "Mizahı çok güçlü.",
     "average": "4,5", "votes": 2},
    {"title": "Yüzyıllık Yalnızlık", "by": "Zeynep", "note": "Uzun zamandır listemde.",
     "average": "4,0", "votes": 3},
]

INVITATIONS = [{"club": "Bilim Kurgu Geceleri", "by": "Can"}]
