# Devam notları (2026-12-24 oturumu)

Sıradaki iş: **Faz 2'nin kalanları, ardından Faz 3 planı**.
Faz durumu: [ILERLEME.md](ILERLEME.md) · Kararlar: [KARARLAR.md](KARARLAR.md)

## Yapılanlar

- **Faz 0 (yerel prototip):** tamamlandı. Kütüphane akışı gerçek; asistan, kulüp, toplantı, bildirim, istatistik ve rozet ekranları "Örnek veri".
- **Faz 1 (altyapı ve giriş):** Google girişi dışında tamamlandı ve yayında doğrulandı.
  - `django-allauth` (kullanıcı adı veya e-posta), parola değiştirme/sıfırlama, hız sınırı, avatar, hesap silme.
  - Supabase Postgres ve Storage, `/healthz/`, `vercel.json`, üretim güvenlik ayarları.
  - Üretim migration'ı uygulandı.
  - Vercel'deki 400 hatası: her deploy'un ayrı adresi vardı; uygulama artık Vercel'in bildirdiği adresleri kabul ediyor.
- **Plana eklenen:** Faz 2'de kütüphaneden kitap silme.

## Adresler

- Yayın: https://book-club-seven-chi.vercel.app (`main` dalına push otomatik deploy eder)
- Depo (özel): https://github.com/aliomersimsek/book-club

## Açık konular

- **Google ile giriş:** ertelendi, kullanıcı hatırlatacak.
- **E-posta (SMTP) satırları boş:** şifre sıfırlama yayında çalışmıyor.
- **`GOOGLE_BOOKS_API_KEY` boş:** Faz 2'de gerçek arama için gerekli (`.env.local` ve Vercel). Rehber: [ORTAM_DEGISKENLERI.md](ORTAM_DEGISKENLERI.md).
- **Supabase Data API düğmesi:** kapalı olduğu panelden doğrulanmadı. Tablolar RLS ile korunuyor.
- **Yayında denenmeyenler:** hız sınırı, hesap silme, sayfa ilerlemesi güncelleme.
- **Ev ağı:** modem (Turkcell SIM) `*.vercel.app` bağlantılarını kesiyordu; sonradan açıldı. Kalıcı çözüm kendi alan adı (planda Faz 8).

## Faz 2 durumu (2026-12-25)

Plan onaylandı ve yerelde uygulandı; ayrıntı ve doğrulama [ILERLEME.md](ILERLEME.md) içinde.

Kalanlar:
- Yayında silme ve kapak yükleme denemesi (ayrıca bildirilmedi).
- `GOOGLE_BOOKS_API_KEY` girilince canlı Google Books denemesi.
- Google logosu (indirmeden önce sorulacak).

## Faz 3 durumu (2026-12-25)

Barkod ve QR yerelde uygulandı; kapak tanıma projeden çıkarıldı. Yayında; kullanıcı telefonda barkod okuttu (telefon ve tarayıcı belirtilmedi).

Karar bekleyen: Faz 4 (yapay zekâ asistanı) ücretli Claude API istiyor; kullanıcı ücretli bir şey istemiyor.
