from django.shortcuts import render

SAMPLE = [
    {"title": "Toplantı yaklaşıyor", "body": "Salı Akşamı Okurları buluşmasına 3 gün kaldı.",
     "when": "Bugün", "read": False},
    {"title": "Yeni ortak kitap", "body": "Kulübün yeni kitabı: Tutunamayanlar.",
     "when": "Dün", "read": False},
    {"title": "Rozet kazandın", "body": "İlk Sayfa rozeti senin.",
     "when": "Geçen hafta", "read": True},
]


def index(request):
    return render(request, "notifications/index.html", {"notifications": SAMPLE})
