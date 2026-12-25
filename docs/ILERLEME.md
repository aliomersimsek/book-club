# İlerleme

## Faz durumu

| Faz | Konu | Durum |
|---|---|---|
| 0 | Prototip (yerel) | Uygulandı; kullanıcı incelemesi ve onayı bekliyor |
| 1 | Altyapı ve giriş | Tamamlandı ve yayında doğrulandı |
| 2 | Katalog ve kütüphane | Yayında, kullanıcı denedi; Google Books canlı denemesi bekliyor |
| 3 | Barkod ve QR | Yayında, kullanıcı telefonda denedi |
| 4 | Keşfet (yapay zekâsız) | Yayında, kullanıcı denedi |
| 5 | Kitap kulübü | Yayında, kullanıcı denedi |
| 6 | Toplantı ve geri sayım | Yayında, kullanıcı denedi |
| 7 | İstatistik ve rozet | Yayında, kullanıcı denedi |
| 8 | Yayına hazırlık | Yayında; bilgiler ve iki hesapla deneme bekliyor |

## Kabul kriterleri

### Faz 0
- [x] README adımlarıyla temiz kurulumda uygulama açılıyor.
- [x] Bölüm 8'deki tüm ekranlara menüden ulaşılıyor, 360 px genişlikte taşma yok.
- [x] Kitap ekle → okumaya başla → sayfa gir → bitir → puanla akışı çalışıyor.
- [x] Yüzde, durum geçişi ve başkasının kaydına erişim testleri geçiyor.

Doğrulama (2026-12-24): `pytest` 49 test geçti, `ruff` temiz. README adımları projenin temiz bir kopyasında çalıştırıldı (uv önbelleği ve kurulu Python 3.13 vardı). Ekranlar tarayıcıda 360 px genişlikte ölçüldü; gerçek telefonda denenmedi. Giriş ve kayıt ekranlarına menüden değil, çıkış yapınca ulaşılır.

### Faz 1
- [x] Yayındaki adreste kullanıcı adı veya e-posta + parola ile giriş yapılıyor.
- [x] Veri Supabase'e yazılıyor; ardışık isteklerde prepared statement hatası yok.
- [x] Anon anahtarla tablolar okunamıyor.

Durum (2026-12-24): yayın https://book-club-seven-chi.vercel.app. 69 test (SQLite; Postgres 17'de 68 test, sonradan eklenen adres testi yalnızca SQLite'ta) geçti. Üretimde kayıt, kitap ekleme ve avatar yükleme doğrulandı; avatar Storage'da. Anon anahtarla REST istekleri veri döndürmüyor (503 PGRST002) ve `anon` rolü RLS nedeniyle satır görmüyor (23/23 tablo, politika yok). Doğrulanmadı: şifre sıfırlama (SMTP boş), yayında hız sınırı ve hesap silme, Data API düğmesi sonradan kullanıcı tarafından kapalı olarak doğrulandı.

### Faz 2
- [ ] Türkçe ve yabancı kitap aranıp eklenebiliyor; kaynak çökünce elle giriş çalışıyor. (Open Library ile yerelde denendi; Google Books anahtar olmadığı için canlı denenmedi.)
- [x] Aynı kitap iki kez eklenemiyor.
- [x] Kitap onayla kütüphaneden kaldırılıyor; başkasının kaydı kaldırılamıyor.
- [x] Özel yorum başka kullanıcıya hiçbir yerde görünmüyor.

Doğrulama (2026-12-25): 95 test SQLite ve Postgres 17 üzerinde geçti, `ruff` temiz. Tarayıcıda 360 px genişlikte Open Library araması (ad ve ISBN), ekleme ve onaylı kaldırma denendi. Doğrulanmadı: Google Books canlı yanıtı, dil filtresinin canlı sonucu, tarayıcıdan kapak yükleme (testte geçiyor), gerçek telefon.

Yayın (2026-12-25): `catalog.0003` üretime uygulandı, deploy başarılı; `/healthz/`, giriş ve statik dosyalar 200. Google Books anahtarı girildi ve canlı arama yerelde doğrulandı (ad, İngilizce dil filtresi, ISBN). Kullanıcı yayında denedi ve çalıştığını bildirdi; kitap silme ve kapak yüklemenin yayında denendiği ayrıca belirtilmedi.

### Faz 3
- [ ] Gerçek kitap barkodu Android Chrome ve iOS Safari'de okunuyor (cihaz testini kullanıcı yapar).
- [x] Kamera izni yokken diğer yollar kullanılabiliyor.

Doğrulama (2026-12-25): 111 test (SQLite) geçti, `ruff` temiz; veritabanı değişikliği yok. Tarayıcıda 360 px genişlikte sahte kamera akışındaki çizilmiş EAN-13 barkod ve yüklenen QR görseli okundu; izin reddi taklit edildiğinde yönlendirme mesajı çıktı. Doğrulanmadı: gerçek kamera, Android Chrome, iOS Safari, yayın.

Yayın (2026-12-25): deploy başarılı. Kullanıcı yayında telefonda barkodun okunduğunu bildirdi; hangi telefon ve tarayıcıyla denediği belirtilmediği için Android Chrome ve iOS Safari kriteri işaretlenmedi.

Kullanıcı barkod okumayı iPhone'da denedi, çalışıyor (2026-12-25). Android Chrome denenmediği için ilk kriter işaretlenmedi.

### Faz 4
- [x] "Bilim kurgu, Türkçe, en çok 300 sayfa" filtresi yalnızca uyan kitapları döndürüyor.
- [x] Öneriler kütüphanedeki kitapları içermiyor. (Farklı adlı çeviriler tanınmaz.)
- [x] Open Library yanıt vermezse sayfa açılıyor, katalogdan gelenler görünüyor.
- [x] En çok eklenenlerde kişisel bilgi ve elle eklenen kitap görünmüyor.

Doğrulama (2026-12-25): 122 test (SQLite) geçti, `ruff` temiz; veritabanı değişikliği yok. Tarayıcıda 360 px genişlikte filtre ve gerçek Open Library ile öneri denendi. Doğrulanmadı: yayın, gerçek telefon.

Düzeltme (2026-12-25): kullanıcı yayında filtrenin sonuç bulamadığını bildirdi (katalog küçük). Filtre artık Open Library'de de arıyor; 125 test geçti, "polisiye, en çok 500" ve "kişisel gelişim, Türkçe, en çok 300" yerelde sonuç verdi. Ardından Google Books listesi eklendi (kullanıcı isteği). Yayına alındı ve kullanıcı filtrenin sonuç verdiğini bildirdi.

### Faz 5
- [x] Davet bağlantısı süre dolunca veya iptal edilince çalışmıyor.
- [x] Bir üye sayfa girince panodaki yüzdesi güncelleniyor; farklı baskılar doğru hesaplanıyor.
- [x] Üye olmayan kulüp sayfasını göremiyor.
- [x] Üye başına öneri başına tek puan var.

Doğrulama (2026-12-25): 145 test SQLite ve Postgres 17'de geçti, `ruff` temiz. Tarayıcıda 360 px genişlikte bağlantı oluşturma, öneri, okumaya başlama, öneriyi ortak kitap yapma ve ikinci üyede bildirim denendi. Davete katılma yalnızca testlerle denendi. Üretim migration'ı ve deploy yapıldı (2026-12-25). Kullanıcı yayında kulüp akışının çalıştığını bildirdi (2026-12-25).

### Faz 6
- [x] Toplantı ertelenince ve iptal edilince davranış doğru.
- [x] Gece yarısı çevresinde gün hesabı İstanbul saatine göre doğru.
- [x] Üye olmayan toplantıyı göremiyor; yalnızca yönetici değiştirebiliyor.

Doğrulama (2026-12-25): 152 test SQLite ve Postgres 17'de geçti, `ruff` temiz. Tarayıcıda 360 px genişlikte geri sayım ve toplantı değiştirme denendi; iptal yalnızca testlerle. Motivasyon cümleleri eklendi (154 test, SQLite). Üretim migration'ı ve deploy yapıldı. Kullanıcı yayında toplantı ve geri sayımın çalıştığını bildirdi (2026-12-25).

### Faz 7
- [x] İstatistikler elle hesaplanmış örnek veriyle birebir tutuyor.
- [x] Eksik ay veya sayfa sayısı hataya yol açmıyor.
- [x] Rozet yalnızca bir kez veriliyor; geçmiş veriler için `backfill_badges` komutu var.

Doğrulama (2026-12-25): 162 test SQLite ve Postgres 17'de geçti, `ruff` temiz. Tarayıcıda 360 px genişlikte istatistik, grafik ve profil rozetleri denendi. Üretim migration'ı, deploy ve `backfill_badges` yapıldı. Kullanıcı yayında istatistik ve rozetlerin çalıştığını bildirdi (2026-12-25).

### Faz 8
- [x] `manage.py check --deploy` uyarıları giderildi veya gerekçelendirildi (W005, W021 gerekçeli susturuldu).
- [x] Tüm testler Postgres üzerinde geçiyor (170 test, Postgres 17).
- [ ] İki gerçek hesapla uçtan uca kulüp senaryosu yayında tamamlandı.

Yapılanlar (2026-12-25): yönetici paneli ve yorum gizleme, gizlilik sayfası, ana ekrana ekleme, erişim testleri, ana sayfa ve kulüp listesinde sorgu tekrarı giderildi, `backup` komutu. Üretimde yalnızca okuma ile bakıldı: demo hesap yok, 30 tablonun hepsinde RLS açık. Üretim migration'ı (`library.0002`, `admin`) ve deploy yapıldı. Doğrulanmadı: gizlilik metninin onayı ve iletişim bilgisi, yayında hız sınırı ve hesap silme, gerçek telefonda ana ekrana ekleme.
