"""Static examples shown until the assistant is built in phase 4."""

CHAT = [
    {"role": "user", "content": "300 sayfadan kısa, Türkçe bir bilim kurgu önerir misin?"},
    {"role": "assistant", "content": "Kısa ve sürükleyici bir seçenek: aşağıdaki karta bak."},
]
CHAT_BOOK = {"title": "Fahrenheit 451", "author": "Ray Bradbury", "pages": 208}

RECOMMENDATIONS = [
    {"title": "Körlük", "author": "José Saramago",
     "reason": "Toplum eleştirisi içeren romanları yüksek puanlıyorsun."},
    {"title": "Dune", "author": "Frank Herbert",
     "reason": "Kütüphanende bilim kurgu ağırlıkta."},
    {"title": "Puslu Kıtalar Atlası", "author": "İhsan Oktay Anar",
     "reason": "Tarih ve fantastiği birleştiren kitaplar ilgini çekebilir."},
]

POPULAR = [
    {"rank": 1, "title": "Kürk Mantolu Madonna", "author": "Sabahattin Ali"},
    {"rank": 2, "title": "Simyacı", "author": "Paulo Coelho"},
    {"rank": 3, "title": "1984", "author": "George Orwell"},
    {"rank": 4, "title": "Suç ve Ceza", "author": "Fyodor Dostoyevski"},
]
POPULAR_SOURCE = {"name": "Örnek liste (gerçek bir kaynak değil)", "updated": "—"}
