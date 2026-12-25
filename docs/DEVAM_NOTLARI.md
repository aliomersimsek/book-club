# Devam notları (2026-12-24 oturumu)

Güncel durum en alttaki bölümde.
Faz durumu: [ILERLEME.md](ILERLEME.md) · Kararlar: [KARARLAR.md](KARARLAR.md)

## Yapılanlar

- **Faz 0 (yerel prototip):** tamamlandı. Kütüphane akışı gerçek; asistan, kulüp, toplantı, bildirim, istatistik ve rozet ekranları "Örnek veri".
- **Faz 1 (altyapı ve giriş):** tamamlandı ve yayında doğrulandı.
  - `django-allauth` (kullanıcı adı veya e-posta), parola değiştirme/sıfırlama, hız sınırı, avatar, hesap silme.
  - Supabase Postgres ve Storage, `/healthz/`, `vercel.json`, üretim güvenlik ayarları.
  - Üretim migration'ı uygulandı.
  - Vercel'deki 400 hatası: her deploy'un ayrı adresi vardı; uygulama artık Vercel'in bildirdiği adresleri kabul ediyor.
- **Plana eklenen:** Faz 2'de kütüphaneden kitap silme.

## Adresler

- Yayın: https://book-club-seven-chi.vercel.app (`main` dalına push otomatik deploy eder)
- Depo (özel): https://github.com/aliomersimsek/book-club

## Açık konular

- **E-posta (SMTP) satırları boş:** şifre sıfırlama yayında çalışmıyor.
- **Yayında denenmeyenler:** hız sınırı, hesap silme, sayfa ilerlemesi güncelleme.
- **Ev ağı:** modem (Turkcell SIM) `*.vercel.app` bağlantılarını kesiyordu; sonradan açıldı. Kalıcı çözüm kendi alan adı (planda Faz 8).

## Faz 2 durumu (2026-12-25)

Plan onaylandı ve yerelde uygulandı; ayrıntı ve doğrulama [ILERLEME.md](ILERLEME.md) içinde.

Kalanlar:
- Yayında silme ve kapak yükleme denemesi (ayrıca bildirilmedi).
- Google Books anahtarı girildi, yerelde doğrulandı; yayında Google sonucu görüldüğü henüz bildirilmedi.

## Faz 3 durumu (2026-12-25)

Barkod ve QR yerelde uygulandı; kapak tanıma projeden çıkarıldı. Yayında; kullanıcı telefonda barkod okuttu (telefon ve tarayıcı belirtilmedi).

Faz 4 yapay zekâsız Keşfet olarak yayında ve kullanıcı denedi. Faz 5 (kitap kulübü) yayında ve kullanıcı denedi. Faz 7 (istatistik ve rozet) yayında ve kullanıcı denedi. Sıradaki iş: Faz 8 (yayına hazırlık) planı.

Arayüz yenilemesi 2026-12-25 tarihinde yayınlandı ve kullanıcı telefonda denedi.

Faz 8 yayında. Kalan: `createsuperuser`, ardından iki hesapla deneme.

Yerelde hazır, yayında değil (2026-12-26): e-posta değiştirme, ana ekrana ekleme pop-up'ı, açık/koyu tema, İngilizce. Yayında `accounts.0004_profile_language` migration'ı gerekir. İngilizce gizlilik metni (`templates/_privacy_en.html`) onay bekliyor.
