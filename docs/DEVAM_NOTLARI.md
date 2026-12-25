# Devam notları (son güncelleme: 2026-12-26)

Faz durumu: [ILERLEME.md](ILERLEME.md) · Kararlar: [KARARLAR.md](KARARLAR.md)

## Güncel durum

Uygulama (Marginalia) yayında; planın son fazı olan Faz 8 tamamlandı.

- Yayın: https://book-club-seven-chi.vercel.app (`main` dalına push otomatik deploy eder)
- Depo (özel): https://github.com/aliomersimsek/book-club
- **Canlı veritabanı 2026-12-26'da kullanıcı isteğiyle yedeksiz sıfırlandı:** hesap, kitap, kulüp yok; yalnızca 20 kitap türü ve tablo yapısı var. Yerel SQLite değişmedi.

## Yayında olanlar

- Hesap: kayıt, giriş, parola değiştirme ve sıfırlama (SMTP `marginalia@takastudios.com`, çalışıyor), e-posta değiştirme, hesap silme.
- Kütüphane ve katalog (Google Books, Open Library, elle ekleme, barkod/QR), Keşfet, kitap kulübü, toplantı ve geri sayım, bildirimler, istatistik ve rozetler.
- Yönetici paneli (`/yonetim/`), gizlilik metni (`/gizlilik/`), ana ekrana ekleme (yeni kayıtta bir kez anlatan pop-up), açık/koyu tema, Türkçe/İngilizce, üst çubukta dil ve tema kısayolları.

## Sonraya bırakılanlar

- Yeni hesap açmak ve yayında pop-up'ı görmek (ana ekran simgesinden değil, tarayıcıdan).
- Yetkili hesap: `DB_TARGET=migration uv run python manage.py createsuperuser`.
- Yedek alışkanlığı: `DB_TARGET=migration uv run python manage.py backup` (Supabase ücretsiz planda otomatik yedek yok).
- Supabase Storage'da `covers/` içinde eski bir kapak dosyası kalmış olabilir; sıfırlamada buradan silinemedi.
- İngilizce gizlilik metni (`templates/_privacy_en.html`) ve Türkçe metindeki son eklemeler kullanıcı onayı bekliyor.
- [ILERLEME.md](ILERLEME.md): Faz 0 onayı ve Faz 2 Google Books canlı denemesi hâlâ "bekliyor" görünüyor.
- Android'de barkod okuma ayrıca doğrulanmadı.

## Bilmek gerekenler

- Ev ağı: modem (Turkcell SIM) `*.vercel.app` bağlantılarını bir ara kesiyordu; kalıcı çözüm kendi alan adı (ücretli, istenmedi).
- Ücretli hizmet istenmiyor. Vercel Hobby yalnızca ticari olmayan kullanım içindir.
- Yeni arayüz metni eklenince `locale/en` çevirisi güncellenip `django.mo` commit edilir (komutlar `CLAUDE.md` içinde).
