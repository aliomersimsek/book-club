# Kitap Uygulaması: Proje Planı

Bu dosya projenin tek gereksinim kaynağıdır. Claude Code bunu proje kökünde okur ve işi faz faz yürütür. "Kitaplık" geçici addır; ad tek bir ayardan (`APP_NAME`) gelsin.

**İçindekiler:** 1 Çalışma kuralları · 2 Ürün özeti · 3 Teknoloji · 4 Mimari · 5 Veri modeli · 6 Özellikler · 7 Yapay zekâ · 8 Ekranlar · 9 Güvenlik · 10 Fazlar · 11 Ortam değişkenleri · 12 Kullanıcının yapacakları · 13 Kapsam dışı

---

## 1. Claude Code için çalışma kuralları

1. **Aynı anda tek faz.** Faz bitince dur, özet ver, onay bekle. Onay gelmeden sonraki faza geçme.
2. **Her faza planla başla.** Kod yazmadan önce dokunacağın dosyaları ve adımları kısaca listele.
3. **Faz ancak kabul kriterleri sağlanınca biter.** Testleri gerçekten çalıştır, sonucu yaz. Doğrulayamadığın maddeyi "doğrulanmadı" diye işaretle; geçmiş gibi gösterme.
4. **Kapsamı genişletme.** Burada olmayan özelliği ekleme, öneri olarak yaz. Plan belirsizse ve karar geri alması zor bir şeyse sor; değilse makul olanı seç ve `docs/KARARLAR.md` dosyasına bir satır yaz.
5. **Gizli anahtar isteme ve yazma.** Anahtarları kullanıcı `.env.local` dosyasına ve Vercel paneline kendisi girer. Koda, loga, teste veya commit'e anahtar koyma.
6. **Güncel dokümana bak.** Vercel, Supabase, django-allauth ve Claude API ayarlarını hafızadan yazma; resmî dokümandan doğrula.
7. **Geri alınamaz işlemden önce sor:** üretim veritabanında migration, veri silme, üretime deploy.
8. **Dil:** Arayüz ve hata mesajları Türkçe; kod, değişken ve commit mesajları İngilizce.

**İlk oturumda oluştur:**
- `CLAUDE.md`: 200 satırın altında. Yalnızca komutlar, mimari özeti, kod kuralları ve bu bölümdeki kurallar. Bu planı `@` ile içe aktarma; "ayrıntı için `PROJE_PLANI.md` içindeki ilgili bölümü oku" diye yaz.
- `docs/ILERLEME.md`: faz durumu ve kabul kriterleri listesi. Her faz sonunda güncelle.
- `docs/KARARLAR.md`: alınan kararlar ve kısa gerekçeleri.

---

## 2. Ürün özeti

Kullanıcıların okudukları kitapları takip ettiği, yapay zekâdan öneri aldığı ve arkadaşlarıyla kitap kulübü yürüttüğü, mobil öncelikli bir web uygulaması.

| Modül | Kullanıcının yapabildiği |
|---|---|
| Hesap | Kullanıcı adı + şifre veya Google ile giriş |
| Kütüphane | Dört sekmede kitap takibi, puan, yorum, okuma tarihi, sayfa ilerlemesi |
| Hızlı ekleme | Barkod/QR tarama, kapak fotoğrafı, arama, elle giriş |
| Yapay zekâ asistanı | Güncel popüler kitaplar, filtreli arama, kişisel öneri |
| Kitap kulübü | Davet, ortak kitap, üye ilerlemesi, öneri ve puanlama |
| Toplantı | Tarih belirleme, yaklaşınca hatırlatma ve motivasyon mesajı |
| İstatistik ve rozet | Okuma istatistikleri, otomatik kazanılan rozetler |

---

## 3. Teknoloji

| Katman | Seçim | Not |
|---|---|---|
| Dil / çatı | Python 3.13, Django 5.2 LTS | 5.2 güvenlik desteği Nisan 2028'e kadar |
| Arayüz | Django şablonları + HTMX + Alpine.js + Tailwind CSS | Ayrı bir frontend projesi yok |
| Veritabanı | Supabase Postgres, `psycopg` 3 | Django ORM ile |
| Dosya | Supabase Storage (S3 uyumlu) + `django-storages` | Elle eklenen kapaklar ve avatarlar |
| Kimlik | `django-allauth` | Supabase Auth **kullanılmıyor**; iki ayrı kullanıcı tablosu oluşmasın |
| Kitap verisi | Google Books API, yedek: Open Library | Google Books anahtarı gerekir |
| Yapay zekâ | Claude API, resmî `anthropic` Python SDK | Yalnızca sunucudan çağrılır |
| Barkod | Tarayıcıda çalışan, bakımı süren bir ZXing tabanlı kütüphane | iOS Safari desteği şart; yalnızca `BarcodeDetector` API'sine güvenme |
| Grafik | Chart.js | |
| Test / kalite | pytest-django, ruff | Dış servisler testte taklit edilir |
| Yayın | Vercel (Python runtime) | |

Tailwind çıktısını projeye derlenmiş CSS olarak koy; Vercel derlemesi Node adımına bağlı olmasın. HTMX, Alpine ve Chart.js dosyalarını CDN yerine `static/` altından sun.

---

## 4. Mimari

```
kitaplik/
├── manage.py
├── pyproject.toml
├── vercel.json
├── .env.example
├── CLAUDE.md
├── PROJE_PLANI.md
├── docs/
├── config/            # settings, urls, wsgi
├── apps/
│   ├── accounts/      # profil, allauth uyarlamaları
│   ├── catalog/       # Book, Author, Genre, dış kaynak istemcileri
│   ├── library/       # UserBook, ilerleme, yorum, puan
│   ├── assistant/     # Claude servis katmanı, sohbet, öneri, kota
│   ├── clubs/         # kulüp, davet, ortak okuma, öneri, toplantı
│   ├── notifications/ # uygulama içi bildirim, e-posta, cron uçları
│   └── stats/         # istatistik, rozet
├── templates/
└── static/
```

İş kuralları her uygulamanın `services.py` dosyasında durur; view'lar ince kalır. Dış servislere (`google_books`, `open_library`, `claude`) yalnızca kendi istemci modülleri üzerinden erişilir.

### Vercel
- Vercel `manage.py` dosyasını bulup giriş noktasını ayarlardan okur. Yalnızca `WSGI_APPLICATION` tanımla.
- `STATIC_ROOT` ayarlıysa `collectstatic` derlemede otomatik çalışır; ayrıca çağırma.
- `vercel.json` içinde `functions` altında `config/wsgi.py` için `maxDuration: 60` ayarla. Claude çağrılarının zaman aşımı bundan kısa olsun (45 sn).
- Dosya sistemi kalıcı değildir. Yüklenen dosyayı diske yazma; sürekli çalışan işçi veya bellek içi önbelleğe güvenme.
- Fotoğrafları tarayıcıda küçült (uzun kenar en fazla 1600 px, JPEG, hedef 1 MB altı). İstek gövdesi sınırlıdır.
- Fonksiyon bölgesini Supabase projesinin bölgesine yakın seç.

### Supabase bağlantısı
- **Uygulama:** paylaşımlı pooler, transaction modu, port `6543` (`DATABASE_URL`).
- **Migration:** session modu, port `5432` (`MIGRATION_DATABASE_URL`).
- Transaction modu prepared statement desteklemez. Ayarlar: `CONN_MAX_AGE = 0`, `DISABLE_SERVER_SIDE_CURSORS = True`, psycopg için `prepare_threshold = None`, `sslmode = require`.
- Migration, Vercel derlemesine bağlanmaz; onayla elle çalıştırılır.
- **Data API'yi kapat.** Django tabloları `public` şemasında oluşur; Data API açık ve RLS kapalıysa tablolar anon anahtarla dışarıdan okunabilir. Uygulama Data API kullanmadığı için kapatılması yeterlidir. Kapatılamazsa tüm tablolarda RLS'yi politika tanımlamadan etkinleştir.
- `django-storages` yalnızca `STORAGES["default"]` için kullanılsın; `staticfiles` Vercel'de kalsın.

### Yerel geliştirme
`DATABASE_URL` yoksa SQLite kullan (prototip ve hızlı test). Faz 1'den sonra testleri Postgres üzerinde de çalıştır. Postgres'e özgü alan türlerinden kaçın.

---

## 5. Veri modeli

Tüm modellerde `created_at` ve `updated_at` vardır. Zamanlar UTC saklanır, `Europe/Istanbul` ile gösterilir.

**accounts**
- `User`: ilk migration'dan itibaren özel model (`AbstractUser`).
- `Profile`: `user`, `display_name`, `avatar`, `yearly_goal` (boş olabilir), `email_notifications` (varsayılan açık).

**catalog**
- `Book`: `title`, `subtitle`, `authors` (M2M), `genres` (M2M), `isbn13` (benzersiz, boş olabilir), `isbn10`, `publisher`, `published_year`, `page_count`, `language`, `description`, `cover_url`, `cover_file`, `source` (google / openlibrary / manual), `source_id`, `created_by`.
- `Author`: `name`.
- `Genre`: `slug`, `name_tr`. Yaklaşık 20 sabit tür (roman, bilim kurgu, fantastik, polisiye, tarih, biyografi, psikoloji, felsefe, kişisel gelişim, şiir, çocuk vb.). Dış kaynakların dağınık kategorileri bir eşleme tablosuyla bunlara çevrilir; eşleşmeyen "Diğer" olur.
- `PopularList`: `title`, `source_name`, `source_url`, `fetched_at`; `PopularItem`: `list`, `rank`, `book`.

**library**
- `UserBook`: `user`, `book`, `status`, `current_page`, `page_count_override`, `rating` (1–5, boş olabilir), `review`, `review_visibility` (private / public, varsayılan private), `started_on`, `finished_year`, `finished_month`. `(user, book)` benzersiz.
  - `status`: `want` (Okumak istediklerim), `reading` (Okuyor olduklarım), `finished` (Okuduklarım), `abandoned` (Yarım kalanlar).
- `ProgressLog`: `user_book`, `logged_on`, `from_page`, `to_page`.

**assistant**
- `ChatSession`: `user`, `title`; `ChatMessage`: `session`, `role`, `content`, `books` (M2M).
- `Recommendation`: `user`, `book`, `reason`, `basis` (read / library), `dismissed`.
- `AIUsage`: `user`, `day`, `feature`, `request_count`, `input_tokens`, `output_tokens`, `web_searches`.

**clubs**
- `Club`: `name`, `description`, `owner`.
- `Membership`: `club`, `user`, `role` (owner / member). `(club, user)` benzersiz.
- `Invitation`: `club`, `invited_by`, `invited_user` (boş olabilir), `token`, `expires_at`, `status`.
- `ClubReading`: `club`, `book`, `started_on`, `target_date`, `status` (active / completed). Kulüp başına tek aktif kayıt (koşullu benzersizlik kısıtı).
- `ReadingParticipant`: `club_reading`, `user`, `user_book` (boş olabilir).
- `Suggestion`: `club`, `book`, `suggested_by`, `note`, `status` (open / selected / archived).
- `SuggestionRating`: `suggestion`, `user`, `score` (1–5). `(suggestion, user)` benzersiz.
- `Meeting`: `club`, `club_reading`, `starts_at`, `location_or_link`, `note`, `status` (planned / cancelled / done).

**notifications**
- `Notification`: `user`, `kind`, `title`, `body`, `url`, `read_at`, `dedupe_key` (`(user, dedupe_key)` benzersiz), `emailed_at`.

**stats**
- `UserBadge`: `user`, `badge_code`, `earned_at`. `(user, badge_code)` benzersiz. Rozet tanımları kodda tutulur.

---

## 6. Özellikler ve iş kuralları

### 6.1 Giriş
- Kullanıcı adı + şifre ile kayıt ve giriş; Google ile giriş. E-posta kayıtta istenir (şifre sıfırlama ve hatırlatma için).
- Google ile ilk girişte kullanıcı adı otomatik önerilir, kullanıcı değiştirebilir.
- Google e-postası mevcut bir hesapla aynıysa hesaplar kendiliğinden **birleştirilmez**. Kullanıcı şifresiyle girip profilden Google'ı bağlar.
- Giriş denemelerinde hız sınırı, şifre sıfırlama, çıkış, hesap silme bulunur.

### 6.2 Kütüphane
- Dört sekme: **Okuyor olduklarım, Okuduklarım, Okumak istediklerim, Yarım kalanlar**; her birinde kitap sayısı.
- Kütüphane içinde arama, tür filtresi ve sıralama (eklenme, puan, okuma tarihi, ad).
- Durum geçişleri:
  - `reading` seçilince `started_on` boşsa bugün yazılır.
  - `finished` seçilince okuma ayı/yılı bugünün değeriyle dolu gelir ve değiştirilebilir. Yalnızca yıl veya hiç tarih girilmemesi mümkündür; gelecek tarih reddedilir.
  - `finished` olunca `current_page` toplam sayfaya eşitlenir.
  - `abandoned` olunca kalınan sayfa korunur; kitap geri alınırsa oradan devam eder.
- Puan 1–5 yıldızdır, yalnızca `finished` ve `abandoned` kitaplara verilir. Yorum her durumda yazılabilir.
- Yorum varsayılan olarak özeldir. "Herkese açık" yapılırsa kitap detay sayfasında görünür.
- Kitap kütüphaneden kaldırılabilir (onay istenir). Kullanıcının kaydı, puanı, yorumu ve ilerleme geçmişi silinir; kitap katalogda kalır. Kazanılmış rozetler geri alınmaz.

### 6.3 İlerleme
- Kullanıcı bulunduğu sayfayı yazar: `yüzde = round(current_page / toplam * 100)`, 0–100 arasında.
- Toplam sayfa = `page_count_override` varsa o, yoksa `book.page_count`. Baskılar farklı olabildiği için kullanıcı kendi baskısının sayfa sayısını girebilir.
- Toplam bilinmiyorsa yüzde yerine sayfa sayısı girme isteği gösterilir. Toplamı aşan sayfa reddedilir.
- Her değişiklik `ProgressLog` yazar. Geriye düzeltme serbesttir; istatistikte negatif sayfa sayılmaz.
- Son sayfaya ulaşılınca "Bitirdin mi?" diye sorulur; onaylanırsa durum `finished` olur.

### 6.4 Kitap ekleme
1. **Barkod / QR:** Kitap arkasındaki kod genellikle QR değil, EAN-13 barkodudur (ISBN; 978/979 ile başlar). Tarayıcı ikisini de okusun. QR içinde ISBN veya ISBN içeren bir bağlantı varsa ISBN çıkarılır; yoksa "Bu kodda kitap bilgisi yok" denir. QR'daki bağlantı otomatik açılmaz ve sunucudan istek atılmaz. ISBN kontrol basamağı doğrulanır.
2. **Kapak fotoğrafı:** Fotoğraf Claude görüntü analizine gönderilir; ad, yazar ve güven düzeyi alınır, katalogda aranır, en fazla 5 aday gösterilir. Kullanıcı seçmeden kitap eklenmez. Tanıma fotoğrafı saklanmaz.
3. **Arama:** Ad, yazar veya ISBN.
4. **Elle giriş:** Hiçbir kaynakta yoksa ad ve yazar zorunlu, gerisi isteğe bağlı.

ISBN arama sırası: yerel veritabanı → Google Books → Open Library → elle giriş (ISBN dolu gelir). Türkçe kitaplarda dış kaynak eksik kalabileceği için elle giriş birinci sınıf bir yoldur. Kamera izni reddedilirse ISBN yazma ve galeriden fotoğraf seçme sunulur. Kamera yalnızca HTTPS veya `localhost` üzerinde çalışır.

Aynı kitap zaten kütüphanedeyse yeni kayıt açılmaz; mevcut kayıt gösterilir.

### 6.5 Kitap kulübü
- Kullanıcı kulüp kurar ve sahibi olur. Davet iki yolla yapılır: kullanıcı adıyla (uygulama içi bildirim) veya 7 gün geçerli, iptal edilebilir bağlantıyla.
- Yalnızca üyeler kulüp içeriğini görür. Sahip; üye çıkarabilir, kitap seçebilir, toplantı belirleyebilir. Sahip ayrılmadan önce sahipliği devreder veya kulübü siler.
- **Ortak kitap:** Sahip kitabı seçince üyelere bildirim gider. Her üye "Okumaya başla" ile kitabı kütüphanesine ekler; kitap zaten varsa mevcut kayıt bağlanır.
- **İlerleme panosu:** Her üyenin adı, avatarı ve okuma **yüzdesi** görünür (baskılar farklı olduğundan sayfa değil yüzde esastır). Başlamayan üye "Henüz başlamadı", bırakan "Yarım bıraktı" olarak görünür. Diğer kitapları, puanları ve özel yorumları gösterilmez.
- **Öneri:** Her üye not ekleyerek kitap önerebilir; üyeler 1–5 puan verir ve puanını değiştirebilir. Öneren kendi önerisini puanlayamaz. Liste ortalama puan, sonra oy sayısına göre sıralanır. Sahip bir öneriyi tek tıkla sıradaki ortak kitap yapabilir.

### 6.6 Toplantı ve hatırlatma
- Sahip tarih, saat, yer veya bağlantı belirler; değişiklik ve iptalde üyelere bildirim gider.
- Hatırlatma 7 gün, 3 gün, 1 gün kala ve toplantı günü gönderilir: uygulama içi bildirim ve (açıksa) e-posta. Ayrıca ana sayfada geri sayım gösterilir.
- Mesaj üyenin durumuna göre motive eder: kalan sayfa ve günden günlük hedef hesaplanır ("Günde 18 sayfayla toplantıya yetişirsin"). Geride kalanı utandıran dil kullanılmaz; bitiren tebrik edilir.
- Günlük hedef kodda hesaplanır. Faz 6'da cümleler hazır bir havuzdan (en az 30 Türkçe cümle) seçilir. Claude ile kişiselleştirme isteğe bağlıdır; hata olursa havuza dönülür.
- Zamanlama: `vercel.json` içindeki günlük cron, `/cron/daily/` ucunu çağırır (Hobby planda günde bir kez, belirtilen saat dilimi içinde). Vercel cron'u eski özellik sayıp Schedules'a geçiriyor; uygulama sırasında dokümana bak ve kararı yaz. Uç, iş mantığını bir servise bırakır; tetikleyici sonradan değişebilsin.
- Uç, `Authorization: Bearer <CRON_SECRET>` başlığını doğrular. İki kez çalışsa bile `dedupe_key` sayesinde aynı hatırlatma tekrar gitmez. Bir gün atlanırsa yalnızca en güncel hatırlatma gönderilir. Tarih değişirse hatırlatmalar yeni tarihe göre yeniden hesaplanır.

### 6.7 İstatistik
Yıl seçilebilir. Gösterilecekler: biten kitap ve sayfa sayısı, aylık kitap grafiği, tür dağılımı, en çok okunan yazarlar, ortalama puan ve puan dağılımı, ortalama kitap uzunluğu, tamamlama oranı (biten / (biten + yarım)), okuma serisi, yıllık hedef ilerlemesi.

- Yıllık ve aylık değerler `finished_year` ve `finished_month` alanlarından hesaplanır. Ayı bilinmeyen kitap yıl toplamına girer, aylık grafikte ayrıca belirtilir.
- Seri ve günlük sayfa yalnızca `ProgressLog` kaydından hesaplanır. Sayfa sayısı bilinmeyen kitap sayfa toplamına katılmaz ve bu belirtilir.

### 6.8 Rozetler
Rozetler ilgili olaydan sonra kontrol edilir, bir kez kazanılır ve geri alınmaz. Kazanınca bildirim çıkar. Profilde kazanılanlar ve kilitli olanların ilerlemesi görünür.

| Kod | Rozet | Koşul |
|---|---|---|
| `first_book` | İlk Sayfa | 1 kitap bitir |
| `books_10` / `books_50` / `books_100` | Kitap Kurdu I / II / III | 10 / 50 / 100 kitap bitir |
| `pages_1000` / `pages_10000` | Sayfa Avcısı I / II | Toplam 1.000 / 10.000 sayfa |
| `streak_7` / `streak_30` | Seri Okur I / II | 7 / 30 gün üst üste ilerleme gir |
| `genres_5` | Kaşif | 5 farklı türde kitap bitir |
| `long_book` | Maratoncu | 500+ sayfalık kitap bitir |
| `reviews_10` | Eleştirmen | 10 kitaba yorum yaz |
| `goal_reached` | Hedef Tamam | Yıllık hedefe ulaş |
| `club_founder` | Kurucu | Kulüp kur ve en az 1 üye katılsın |
| `club_finisher` | Takım Oyuncusu | 3 kulüp kitabını bitir |

---

## 7. Yapay zekâ (Claude API)

### Modeller
Model adları ortam değişkeninden okunur, koda gömülmez.

| İş | Önerilen model | Fiyat (1M token, girdi / çıktı) |
|---|---|---|
| Asistan, öneri, popüler liste | `claude-sonnet-5-6` | 2 $ / 10 $ |
| Kapak tanıma, motivasyon cümlesi | `claude-haiku-5-5` | 0,10 $ / 0,50 $'dan başlayan |

Web araması ayrıca ücretlidir (1.000 arama yaklaşık 10 $). Fiyatlar Aralık 2026 itibarıyladır; kesin değer için resmî fiyat sayfasına bak.

### Servis katmanı
Tüm çağrılar `assistant/claude_client.py` üzerinden yapılır: zaman aşımı, sınırlı yeniden deneme, kota kontrolü, kullanım kaydı ve anlaşılır Türkçe hata mesajı burada toplanır. Sonnet 5.6'da düşünme hep açıktır; `max_tokens` değerini buna yer bırakacak şekilde seç, parametreleri dokümandan doğrula. Yapılandırılmış yanıtları şemayla iste ve sunucuda doğrula.

### Asistan
Claude'a verilecek araçlar:
- `search_books`: metin, yazar, tür, dil, yıl aralığı, sayfa aralığı.
- `get_popular_books`: tür ve dil filtresiyle kayıtlı popüler listeler.
- `get_my_library`: oturumdaki kullanıcının kütüphane özeti. Kullanıcı kimliği sunucudan gelir, modelden **alınmaz**.

Yanıttaki kitaplar kart olarak çıkar; "Kütüphaneme ekle" düğmesini kullanıcı basar, model kendisi ekleme yapmaz. Tek istekte en fazla 4 araç turu olur. Sohbetin yanında yapay zekâsız çalışan klasik filtre formu da bulunur (tür, dil, yazar, yıl, sayfa).

### Popüler kitaplar
Google Books'ta "güncel popüler" listesi yoktur. Bu yüzden günlük cron, listesi 7 günden eskiyse Claude'un web arama aracıyla güncel çok satan listelerini (Türkiye ve dünya) bulur, kitapları katalogla eşler ve `PopularList` olarak kaydeder. Tüm kullanıcılar aynı kaydı görür; her ziyarette arama yapılmaz. Ekranda kaynak adı, bağlantı ve güncellenme tarihi gösterilir. Yenileme başarısızsa eski liste tarihiyle kalır. Web araması Claude Console'da etkin olmalıdır.

### Öneri
- İki mod: **okuduklarıma göre** (biten kitaplar ve puanlar) ve **kütüphanemdeki türlere göre** (tüm raflar).
- Modele kısa özet gider: en çok 40 kitap (ad, yazar, tür, puan) ve tür dağılımı. Yorum metni, e-posta ve kullanıcı adı gönderilmez.
- 5 öneri ve her birine bir cümlelik gerekçe istenir. Kütüphanede olanlar ve "ilgilenmiyorum" denenler elenir.
- **Her öneri katalogda doğrulanır; bulunamayan kitap gösterilmez.** Böylece uydurma kitap engellenir.
- Üçten az kitabı olan kullanıcıya önce birkaç tür seçtirilir. Sonuç saklanır; "Yenile" denince yeniden üretilir.

### Kota ve kapatma
Kullanıcı başına günlük sınır (ayarlanabilir): 20 asistan mesajı, 5 öneri yenileme, 20 kapak tanıma. Ayrıca tüm uygulama için günlük üst sınır bulunur. `AI_ENABLED=false` olunca uygulamanın geri kalanı sorunsuz çalışır.

---

## 8. Ekranlar

Mobil öncelikli (360 px'den başlayarak). Mobilde alt menü: **Ana sayfa, Kütüphane, Ekle, Kulüpler, Asistan**. Profil sağ üsttedir.

| Ekran | İçerik |
|---|---|
| Giriş / kayıt | Kullanıcı adı-şifre, Google düğmesi, şifre sıfırlama |
| Ana sayfa | Okunan kitaplar ve hızlı sayfa güncelleme, yaklaşan toplantı, öneriler, popülerler |
| Kütüphane | Dört sekme, arama, filtre, sıralama |
| Kitap detayı | Bilgiler, durum, ilerleme, puan, yorum, okuma ayı/yılı, herkese açık yorumlar |
| Kitap ekle | Barkod/QR, kapak fotoğrafı, arama, elle giriş |
| Keşfet / Asistan | Sohbet, filtre formu, popüler listeler, öneriler |
| Kulüpler | Kulüp listesi, kulüp kurma, davetler |
| Kulüp detayı | Ortak kitap, ilerleme panosu, toplantı, öneriler, üyeler |
| İstatistik | Yıl seçimi, grafikler, hedef |
| Profil | Rozetler, ayarlar, Google bağlantısı, hesap silme |
| Bildirimler | Liste, okundu işareti |

Her listede boş durum, yükleniyor ve hata görünümü olsun. Grafikler sayısal karşılığıyla birlikte verilsin. Klavye ile kullanım, form etiketleri ve yeterli kontrast sağlansın.

---

## 9. Güvenlik ve gizlilik

- Her sorgu oturumdaki kullanıcıyla veya kulüp üyeliğiyle sınırlanır. Başkasının kaydına erişim 404 döner; bunun için test yazılır.
- `ANTHROPIC_API_KEY` ve diğer anahtarlar tarayıcıya gitmez, loglanmaz. `.env*` dosyaları (`.env.example` hariç) `.gitignore` içindedir.
- Kitap açıklaması, yorum, web sonucu ve fotoğraftaki yazılar modele **veri** olarak verilir; içlerindeki talimatlar uygulanmaz. Model çıktısı HTML olarak güvenilir sayılmaz, kaçışlanır.
- Yüklemede tür, boyut ve gerçek görüntü içeriği denetlenir; konum bilgisi (EXIF) silinir.
- Üretimde: `DEBUG=False`, HTTPS, güvenli çerez, CSRF, dar `ALLOWED_HOSTS`, güvenlik başlıkları.
- Herkese açık yorumlar yönetici panelinden gizlenebilir.
- Hesap silinince kişisel veriler silinir. Yayından önce gizlilik/KVKK metni hazırlanır; kitap listesi özeti ve kapak fotoğrafının Claude API'ye gönderildiği belirtilir. Metni kullanıcı veya hukukçusu onaylar.

---

## 10. Fazlar

### Faz 0: Prototip (yerel)
**Amaç:** Dış servis ve anahtar olmadan tüm akışı tıklanabilir görmek. Kod atılmaz, sonraki fazlar bunun üstüne kurulur.

- Django iskeleti, özel `User`, temel tasarım, mobil menü, SQLite.
- Kullanıcı adı + şifre ile giriş.
- **Gerçekten çalışan:** elle kitap ekleme, dört sekme, durum değiştirme, sayfa girip yüzde görme, puan, yorum, okuma ayı/yılı.
- **Örnek veriyle görünen:** asistan, öneriler, barkod/kapak ekranı, kulüp, ilerleme panosu, toplantı, istatistik, rozet. Bu ekranlarda "Örnek veri" etiketi olur.
- `python manage.py seed_demo`: 3 kullanıcı, 30 kitap, 1 kulüp. Yalnızca `DEBUG` açıkken çalışır.

**Kabul kriterleri**
- [ ] README adımlarıyla temiz kurulumda uygulama açılıyor.
- [ ] Bölüm 8'deki tüm ekranlara menüden ulaşılıyor, 360 px genişlikte taşma yok.
- [ ] Kitap ekle → okumaya başla → sayfa gir → bitir → puanla akışı çalışıyor.
- [ ] Yüzde, durum geçişi ve başkasının kaydına erişim testleri geçiyor.

**Dur:** Kullanıcı tasarımı ve akışı inceleyip onaylasın.

### Faz 1: Altyapı ve giriş
- Supabase bağlantısı, migration akışı, Data API kontrolü, Storage.
- Vercel yayını, ortam değişkenleri, `/healthz/` ucu.
- allauth ile Google girişi, şifre sıfırlama, hız sınırı, profil.

**Kabul kriterleri**
- [ ] Yayındaki adreste iki yöntemle de giriş yapılıyor.
- [ ] Veri Supabase'e yazılıyor; ardışık isteklerde prepared statement hatası yok.
- [ ] Anon anahtarla tablolar okunamıyor.
- [ ] Aynı e-postalı hesaplar kendiliğinden birleşmiyor.

### Faz 2: Katalog ve kütüphane
- Google Books ve Open Library istemcileri, tür eşleme, filtreli arama, yinelenen kitap kontrolü.
- Bölüm 6.2 ve 6.3'teki tüm kurallar, herkese açık yorumlar.
- Kütüphaneden kitap kaldırma.

**Kabul kriterleri**
- [ ] Türkçe ve yabancı kitap aranıp eklenebiliyor; kaynak çökünce elle giriş çalışıyor.
- [ ] Aynı kitap iki kez eklenemiyor.
- [ ] Kitap onayla kütüphaneden kaldırılıyor; başkasının kaydı kaldırılamıyor.
- [ ] Özel yorum başka kullanıcıya hiçbir yerde görünmüyor.

### Faz 3: Barkod, QR ve kapak fotoğrafı
- Tarama ekranı, ISBN doğrulama, istemcide küçültme.
- Claude servis katmanı, kota, kapak tanıma.

**Kabul kriterleri**
- [ ] Gerçek kitap barkodu Android Chrome ve iOS Safari'de okunuyor (cihaz testini kullanıcı yapar).
- [ ] Kamera izni yokken diğer yollar kullanılabiliyor.
- [ ] Kapak tanımada kullanıcı onayı olmadan kitap eklenmiyor; fotoğraf saklanmıyor.
- [ ] Kota dolunca anlaşılır mesaj çıkıyor.

### Faz 4: Yapay zekâ asistanı
- Sohbet, araçlar, popüler liste yenileme, iki modlu öneri, kullanım kaydı.

**Kabul kriterleri**
- [ ] "300 sayfadan kısa, Türkçe bilim kurgu öner" isteği filtreye uygun ve katalogda bulunan kitaplar döndürüyor.
- [ ] Popüler listede kaynak ve tarih görünüyor.
- [ ] Öneriler kütüphanedeki kitapları içermiyor.
- [ ] `AI_ENABLED=false` iken uygulama çalışıyor.

### Faz 5: Kitap kulübü
- Kulüp, davet, üyelik, ortak kitap, ilerleme panosu, öneri ve puanlama, uygulama içi bildirim.

**Kabul kriterleri**
- [ ] Davet bağlantısı süre dolunca veya iptal edilince çalışmıyor.
- [ ] Bir üye sayfa girince panodaki yüzdesi güncelleniyor; farklı baskılar doğru hesaplanıyor.
- [ ] Üye olmayan kulüp sayfasını göremiyor.
- [ ] Üye başına öneri başına tek puan var.

### Faz 6: Toplantı ve hatırlatma
- Toplantı yönetimi, günlük cron, e-posta, motivasyon mesajları, geri sayım.

**Kabul kriterleri**
- [ ] 7 / 3 / 1 / 0 gün hatırlatmaları sahte saatle test ediliyor.
- [ ] Cron iki kez çalışınca tekrar bildirim oluşmuyor; yanlış anahtarla uç reddediyor.
- [ ] Toplantı ertelenince ve iptal edilince davranış doğru.
- [ ] Gece yarısı çevresinde gün hesabı İstanbul saatine göre doğru.

### Faz 7: İstatistik ve rozet
- Bölüm 6.7 ve 6.8.

**Kabul kriterleri**
- [ ] İstatistikler elle hesaplanmış örnek veriyle birebir tutuyor.
- [ ] Eksik ay veya sayfa sayısı hataya yol açmıyor.
- [ ] Rozet yalnızca bir kez veriliyor; geçmiş veriler için `backfill_badges` komutu var.

### Faz 8: Yayına hazırlık
- Güvenlik gözden geçirmesi, sorgu iyileştirme (N+1), erişilebilirlik, hata izleme, yedekleme planı, gizlilik sayfası, ana ekrana eklenebilme (PWA).
- Örnek veri etiketlerinin ve demo kullanıcıların kaldırılması.

**Kabul kriterleri**
- [ ] `manage.py check --deploy` uyarıları giderildi veya gerekçelendirildi.
- [ ] Tüm testler Postgres üzerinde geçiyor.
- [ ] İki gerçek hesapla uçtan uca kulüp senaryosu yayında tamamlandı.

---

## 11. Ortam değişkenleri

`.env.example` dosyasını değerleri boş olarak oluştur.

| Değişken | Faz | Açıklama |
|---|---|---|
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | 0–1 | Django ayarları |
| `APP_NAME`, `SITE_URL` | 0–1 | Uygulama adı ve adresi |
| `DATABASE_URL` | 1 | Supabase transaction pooler (6543) |
| `MIGRATION_DATABASE_URL` | 1 | Supabase session pooler (5432); yalnızca yerelde |
| `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` | 1 | Google girişi |
| `SUPABASE_S3_ENDPOINT`, `SUPABASE_S3_REGION`, `SUPABASE_S3_ACCESS_KEY`, `SUPABASE_S3_SECRET_KEY`, `SUPABASE_BUCKET` | 1 | Dosya depolama |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | 1 | SMTP: şifre sıfırlama, hatırlatma |
| `GOOGLE_BOOKS_API_KEY` | 2 | Kitap arama |
| `ANTHROPIC_API_KEY` | 3 | Claude API anahtarı (uygulama sahibinin) |
| `AI_ENABLED`, `CLAUDE_MODEL_MAIN`, `CLAUDE_MODEL_FAST`, `AI_DAILY_GLOBAL_LIMIT` | 3 | Yapay zekâ ayarları |
| `CRON_SECRET` | 4 | Günlük görev ucu |

Üretim, önizleme ve yerel ortam ayrı değerler kullansın; önizleme yayını üretim veritabanına bağlanmasın.

---

## 12. Kullanıcının yapacakları

Claude Code ilgili faz başlarken bu adımları hatırlatır ve hazır olmasını bekler.

- **Faz 1:** Supabase projesi, Vercel hesabı ve GitHub deposu; Google Cloud'da OAuth istemcisi (yerel ve yayın dönüş adresleri); SMTP hizmeti.
- **Faz 2:** Google Cloud'da Books API'yi açıp anahtar oluşturma.
- **Faz 3:** Claude Console'da API anahtarı ve aylık harcama sınırı; gerçek telefonlarda tarama testi.
- **Faz 4:** Claude Console'da web aramasını etkinleştirme.
- **Faz 8:** Alan adı, gizlilik/KVKK metni onayı. Vercel Hobby planı yalnızca kişisel ve ticari olmayan kullanım içindir; ticari yayında Pro gerekir.

---

## 13. Kapsam dışı

İlk sürümde yok: mobil mağaza uygulaması, tarayıcı push bildirimi, gerçek zamanlı kulüp sohbeti, ödeme, e-kitap okuma, aynı kitabı yeniden okuma kaydı, Goodreads içe aktarma. İstenirse Faz 8'den sonra planlanır.
