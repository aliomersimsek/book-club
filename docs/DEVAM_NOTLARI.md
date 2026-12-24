# Devam notları (2026-12-24 oturumu)

Sıradaki iş: **Faz 2**. Plan aşağıda, henüz **onaylanmadı**; kod yazılmadı.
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
- **`scripts/check_data_api.py`:** RLS açıkken API boş liste (200) dönerse bunu yanlışlıkla "okunabiliyor" sayar; düzeltilmeli.

## Faz 2 planı (onay bekliyor)

1. `google_books` ve `open_library` istemci modülleri; zaman aşımı, Türkçe hata mesajları. Yeni paket yok.
2. Ad, yazar veya ISBN araması, dil filtresi. ISBN sırası: yerel katalog, Google Books, Open Library, ISBN dolu elle giriş.
3. Kataloğa yalnızca kullanıcının seçtiği kitap kaydedilir (sunucu `source_id` ile yeniden çeker). Tür eşleme tablosu; eşleşmeyen "Diğer".
4. Yinelenen kontrolü: ISBN, kaynak kimliği, ad ve yazar.
5. Herkese açık yorumlar, onaylı kitap silme, elle girişte isteğe bağlı kapak yükleme, 6.2 ve 6.3 kurallarının testleri.
6. Kullanıcı başına arama sınırı.

**Karar bekleyen:** elle eklenen kitaplar yalnızca ekleyene mi görünsün (öneri), yoksa ortak mı? Öneri seçilirse `isbn13` benzersizlik kısıtı değişir (üretim migration'ı gerekir) ve hesap silme temizliği güncellenir.

**Diğer öneri:** yorum gizleme için yönetici paneli Faz 8'e kalsın.

**Kaynak şartları (dokümandan):**
- Google Books: sonuçlarda Google atfı ve her kitapta Google Books bağlantısı; sıralama değiştirilmez. Resmî logo indirilecekse önce sorulur. Sayfalar eski tarihli (2011/2012).
- Open Library: `User-Agent` içinde uygulama adı (kullanıcının e-postası gönderilmez); saniyede 1 istek varsayımı; `search.json` içindeki ISBN/sayfa alanları canlı denemeyle doğrulanmalı.

Üretim migration'ı ve push/deploy öncesinde onay istenir.
