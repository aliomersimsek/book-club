# İlerleme

## Faz durumu

| Faz | Konu | Durum |
|---|---|---|
| 0 | Prototip (yerel) | Uygulandı; kullanıcı incelemesi ve onayı bekliyor |
| 1 | Altyapı ve giriş | Migration yapıldı; Vercel yayını ve yayında doğrulama bekliyor |
| 2 | Katalog ve kütüphane | Başlamadı |
| 3 | Barkod, QR, kapak fotoğrafı | Başlamadı |
| 4 | Yapay zekâ asistanı | Başlamadı |
| 5 | Kitap kulübü | Başlamadı |
| 6 | Toplantı ve hatırlatma | Başlamadı |
| 7 | İstatistik ve rozet | Başlamadı |
| 8 | Yayına hazırlık | Başlamadı |

## Kabul kriterleri

### Faz 0
- [x] README adımlarıyla temiz kurulumda uygulama açılıyor.
- [x] Bölüm 8'deki tüm ekranlara menüden ulaşılıyor, 360 px genişlikte taşma yok.
- [x] Kitap ekle → okumaya başla → sayfa gir → bitir → puanla akışı çalışıyor.
- [x] Yüzde, durum geçişi ve başkasının kaydına erişim testleri geçiyor.

Doğrulama (2026-12-24): `pytest` 49 test geçti, `ruff` temiz. README adımları projenin temiz bir kopyasında çalıştırıldı (uv önbelleği ve kurulu Python 3.13 vardı). Ekranlar tarayıcıda 360 px genişlikte ölçüldü; gerçek telefonda denenmedi. Giriş ve kayıt ekranlarına menüden değil, çıkış yapınca ulaşılır.

### Faz 1
- [ ] Yayındaki adreste iki yöntemle de giriş yapılıyor. (Google kısmı ertelendi, bkz. KARARLAR.md)
- [ ] Veri Supabase'e yazılıyor; ardışık isteklerde prepared statement hatası yok.
- [ ] Anon anahtarla tablolar okunamıyor.
- [ ] Aynı e-postalı hesaplar kendiliğinden birleşmiyor. (Google ile birlikte ertelendi)

Durum (2026-12-24): 68 test SQLite ve Postgres 17'de geçti. Kod özel GitHub deposunda. Üretim Supabase'e (Postgres 17) migration uygulandı: 23 tablonun hepsinde RLS açık; transaction pooler üzerinden 12 ardışık sorgu hatasız. Yukarıdaki maddeler yayında henüz **doğrulanmadı**: Vercel yayını yok, anon anahtar testi yapılmadı (`SUPABASE_ANON_KEY` boş), e-posta ayarları boş olduğu için şifre sıfırlama yayında çalışmayacak.

### Faz 2
- [ ] Türkçe ve yabancı kitap aranıp eklenebiliyor; kaynak çökünce elle giriş çalışıyor.
- [ ] Aynı kitap iki kez eklenemiyor.
- [ ] Kitap onayla kütüphaneden kaldırılıyor; başkasının kaydı kaldırılamıyor.
- [ ] Özel yorum başka kullanıcıya hiçbir yerde görünmüyor.

### Faz 3
- [ ] Gerçek kitap barkodu Android Chrome ve iOS Safari'de okunuyor (cihaz testini kullanıcı yapar).
- [ ] Kamera izni yokken diğer yollar kullanılabiliyor.
- [ ] Kapak tanımada kullanıcı onayı olmadan kitap eklenmiyor; fotoğraf saklanmıyor.
- [ ] Kota dolunca anlaşılır mesaj çıkıyor.

### Faz 4
- [ ] "300 sayfadan kısa, Türkçe bilim kurgu öner" isteği filtreye uygun ve katalogda bulunan kitaplar döndürüyor.
- [ ] Popüler listede kaynak ve tarih görünüyor.
- [ ] Öneriler kütüphanedeki kitapları içermiyor.
- [ ] `AI_ENABLED=false` iken uygulama çalışıyor.

### Faz 5
- [ ] Davet bağlantısı süre dolunca veya iptal edilince çalışmıyor.
- [ ] Bir üye sayfa girince panodaki yüzdesi güncelleniyor; farklı baskılar doğru hesaplanıyor.
- [ ] Üye olmayan kulüp sayfasını göremiyor.
- [ ] Üye başına öneri başına tek puan var.

### Faz 6
- [ ] 7 / 3 / 1 / 0 gün hatırlatmaları sahte saatle test ediliyor.
- [ ] Cron iki kez çalışınca tekrar bildirim oluşmuyor; yanlış anahtarla uç reddediyor.
- [ ] Toplantı ertelenince ve iptal edilince davranış doğru.
- [ ] Gece yarısı çevresinde gün hesabı İstanbul saatine göre doğru.

### Faz 7
- [ ] İstatistikler elle hesaplanmış örnek veriyle birebir tutuyor.
- [ ] Eksik ay veya sayfa sayısı hataya yol açmıyor.
- [ ] Rozet yalnızca bir kez veriliyor; geçmiş veriler için `backfill_badges` komutu var.

### Faz 8
- [ ] `manage.py check --deploy` uyarıları giderildi veya gerekçelendirildi.
- [ ] Tüm testler Postgres üzerinde geçiyor.
- [ ] İki gerçek hesapla uçtan uca kulüp senaryosu yayında tamamlandı.
