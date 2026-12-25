# Kararlar

| Tarih | Karar | Gerekçe |
|---|---|---|
| 2026-12-24 | Plan dosyası `docs/PROJE_PLANI.md` konumunda kalır (Bölüm 4 ağacında kökte görünüyor). | Dosya zaten orada; taşımanın faydası yok. |
| 2026-12-24 | Proje kökü mevcut `book_club/` klasörüdür (ağaçtaki `kitaplik/` yerine). | Ad geçici; uygulama adı `APP_NAME` ayarından gelir. |
| 2026-12-24 | Python 3.13 (3.16 alfa yerine); `src/` iskeleti silindi. | Plan 3.13 istiyor, Django 5.2 alfa sürümü desteklemiyor; klasör yapısı Bölüm 4'e uyduruldu. Kullanıcı onayladı. |
| 2026-12-24 | Kütüphane araması, filtre, sıralama, `ProgressLog`, "Bitirdin mi?" ve kişisel sayfa sayısı Faz 0'da gerçek. | Planda ne gerçek ne örnek sayılmıştı; maliyeti düşük. |
| 2026-12-24 | Okuduklarım/yarım rafından çıkan kitabın puanı saklanır, gösterilmez; bitiş tarihi silinir. | Planda belirtilmemiş; veri kaybetmeden düzeltmeye izin verir. |
| 2026-12-24 | `finished` → `reading` geçişinde sayfa sıfırlanır. | Yeniden okuma kapsam dışı; geçiş düzeltme sayılır. |
| 2026-12-24 | Bitirince `ProgressLog` yalnızca kitap `reading` durumundayken yazılır. | Eskiden okunan kitabı rafa koymak bugünün sayfa ve seri istatistiğini şişirmesin. |
| 2026-12-24 | `Book` üzerinde `title_key` ve `search_text` alanları. | SQLite Türkçe harflerde büyük/küçük harf duyarsız arama yapamıyor; I/ı/İ/i eşit sayılır. |
| 2026-12-24 | Elle eklenen kitap, ISBN yoksa başka kullanıcıyla paylaşılmaz. | Gizlilik; ortak katalog davranışı Faz 2'de netleşecek. ISBN eşleşirse aynı kayıt kullanılır. |
| 2026-12-24 | Kayıtta e-posta zorunlu; Google düğmesi ve şifre sıfırlama Faz 0'da pasif. | Bölüm 6.1 e-posta istiyor; diğerleri Faz 1 işi. |
| 2026-12-24 | İstatistik, bildirimler ve profile üst çubuk, ana sayfa ve profilden erişilir. | Alt menü beş öğeyle sınırlı. |
| 2026-12-24 | `Profile.avatar` ve `Book.cover_file` şimdilik metin alanı. | Yükleme Faz 1'de Supabase Storage ile gelecek; Faz 0'da Pillow gerekmez. |
| 2026-12-24 | `DJANGO_DEBUG` varsayılan kapalı; yerelde `.env.local` ile açılır. | Yanlışlıkla üretimde açık kalmasın. |
| 2026-12-24 | Kütüphaneden kitap kaldırma Faz 2'ye eklendi (kullanıcı isteği). Kayıt ve ilerleme geçmişi silinir, katalogdaki kitap kalır. | Yanlış eklenen kitap silinemiyordu. |
| 2026-12-24 | Google ile giriş ertelendi (kullanıcı isteği); kullanıcı hatırlatınca eklenecek. Faz 1 kullanıcı adı + şifre girişiyle ilerler. | Şimdilik istenmiyor. |
| 2026-12-24 | Yerel makine SQLite'ta kalır; Supabase'e `DEBUG` kapalıyken veya `DB_TARGET` ile bağlanılır. Testler her zaman SQLite veya `TEST_DATABASE_URL` kullanır. | Tek Supabase projesi üretimdir; örnek hesaplar ve denemeler oraya gitmemeli. Kullanıcı onayladı. |
| 2026-12-24 | Hesap silme Faz 1'de; kulüp sahibi silemez. Kullanıcının başkasınca kullanılmayan elle eklediği kitaplar da silinir. | Planda hiçbir faza yazılmamıştı; devir Faz 5'te gelecek. |
| 2026-12-24 | Hız sınırı sayaçları veritabanı önbelleğinde; istemci IP'si `x-vercel-forwarded-for`. | Serverless örnekler belleği paylaşmaz; başlığı Vercel yazar. |
| 2026-12-24 | E-posta doğrulaması kapalı (`ACCOUNT_EMAIL_VERIFICATION=none`). | Planda istenmiyor ve SMTP henüz yok. |
| 2026-12-24 | Avatar en fazla 4 MB; sunucuda 512 px JPEG olarak yeniden kodlanır. | Vercel istek sınırı 4,5 MB; yeniden kodlama EXIF konumunu siler. |
| 2026-12-24 | `check --deploy` W005 ve W021 bırakıldı. | `vercel.app` alt alan adında HSTS preload/subdomain ayarı bizim kararımız değil; alan adı Faz 8'de. |
| 2026-12-24 | Vercel'in bildirdiği deploy, dal ve üretim adresleri `ALLOWED_HOSTS` ve `CSRF_TRUSTED_ORIGINS` listelerine eklenir; joker (`.vercel.app`) kullanılmaz. | Her deploy ayrı adres alıyor ve 400 veriyordu; liste dar kalıyor. |
| 2026-12-25 | Elle eklenen kitaplar yalnızca ekleyene görünür; ISBN benzersizliği ortak katalogda ve kullanıcı başına ayrıdır. | Kullanıcı onayladı; hatalı kayıtlar başkalarına yayılmaz. |
| 2026-12-25 | Yorum gizleme için yönetici paneli Faz 8'e kaldı. | Kullanıcı onayladı. |
| 2026-12-25 | Arama sınırı kullanıcı başına dakikada 20, günde 200; sonuçlar 1 saat önbellekte. | Dış kaynak kotalarını korur. |
| 2026-12-25 | Seçilen arama sonucu sunucu önbelleğinden okunur, formdan veya yeniden istekle alınmaz. | Uydurma kayıt engellenir, ek dış istek yapılmaz. |
| 2026-12-25 | Elle eklenen kitap kütüphaneden kaldırılınca, başka yerde kullanılmıyorsa kapağıyla silinir. | Kimsenin göremeyeceği kayıt birikmez. |
| 2026-12-25 | Google sonuçlarının altında Google'ın "powered by Google" görseli (`static/img/google-poweredby.png`) gösterilir. | Google Books atıf şartı; indirmeyi kullanıcı onayladı. |
| 2026-12-25 | Kapak fotoğrafından tanıma projeden çıkarıldı; ücretli servis eklenmez. Elle girişte kapak görseli yükleme kalır. | Kullanıcı isteği. |
| 2026-12-25 | Barkod için `barcode-detector` 3.2.6 ve `zxing-wasm` 3.1.9 (MIT) `static/vendor` altından sunulur; çözümleme tarayıcıda yapılır. | iOS Safari'de `BarcodeDetector` güvenilir değil; dış sunucuya istek gitmez. |
| 2026-12-25 | Okunan kod sunucuya POST ile gider, yalnızca ISBN ayıklanır. | QR içeriği kişisel olabilir; adres çubuğuna ve loglara yazılmasın. |
| 2026-12-25 | Bitmiş kitap, sayfa sayısı bilinmese de %100 gösterilir (kütüphane listesinde de). | Kullanıcı isteği. |
| 2026-12-25 | Yapay zekâ asistanı çıkarıldı; yerine yapay zekâsız Keşfet (filtre, öneri, en çok eklenenler). Adres `/kesfet/`. | Kullanıcı ücretli servis istemiyor; planı onayladı. |
| 2026-12-25 | Önerilerde Google Books değil Open Library kullanılır. | Google şartları sonuçların süzülmesine izin vermiyor. |
| 2026-12-25 | En çok eklenenler için alt sınır 3 okur. | Az kullanıcıda kimin ne okuduğu anlaşılmasın. |
| 2026-12-25 | Filtre Open Library'de de arar; ölçütleri kaynak uygular, Google Books kullanılmaz. | Katalog küçük olduğu için kullanıcı sonuç bulamadı; Google sonuçları süzülemiyor. |
| 2026-12-25 | Filtrede Google Books ayrı ve süzülmemiş listelenir; dil Türkçe ise tür Türkçe kelimeyle aranır. | Kullanıcı istedi; Google süzmeye izin vermiyor, `subject:` aramasında dil ayarını yok sayıyor. |
| 2026-12-25 | Google ile giriş projeden çıkarıldı; önceki erteleme kararının yerine geçer. | Kullanıcı isteği. |
| 2026-12-25 | Kulüpte seçilen veya önerilen elle girilmiş kitap o kulübün üyelerine görünür; "Okumaya başla" diyen üyenin kütüphanesine bağlanır. Kitap yalnızca kendi kütüphanesindeki görünür kitaplardan seçilir. | Faz 5 planı, kullanıcı onayı. |
| 2026-12-25 | Davet yalnızca sahipte; bağlantı süresi dolana kadar çok kişilik; üye çıkarılınca açık bağlantılar iptal edilir. | Faz 5 planı; çıkarılan üye eski bağlantıyla geri girmesin. |
| 2026-12-25 | Ayrılan üyenin puanları silinir, önerileri kalır; hesap silinince önerileri de silinir. | Faz 5 planı ve bölüm 9. |
| 2026-12-25 | Hesap silinirken başkalarının kullandığı elle girilmiş kitap bir kullanana devredilir. | Sahipsiz kalırsa ortak kataloğa geçip herkese görünürdü. |
| 2026-12-25 | Hatırlatma (7/3/1/0 gün), cron, e-posta bildirimi ve motivasyon cümlesi havuzu projeden çıkarıldı; toplantı, geri sayım ve günlük hedef kalır. Profildeki e-posta bildirimi kutusu kaldırıldı, veritabanı alanı duruyor. | Kullanıcı isteği. |
| 2026-12-25 | Motivasyon cümleleri geri eklendi; hatırlatmayla değil geri sayımla gösterilir. | Kullanıcı isteği; önceki çıkarma kararının bu kısmı değişti. |
| 2026-12-25 | Kulüpte ekranda "sahip" yerine "yönetici" denir; koddaki `owner` adı değişmez. | Kullanıcı isteği. |
| 2026-12-25 | Doğrudan "Okuduklarım"a eklenen kitabın okuma tarihi boş kalır. Rafı sonradan "Okuduklarım"a taşınanda bugün yazılır. | Kullanıcı seçimi; eski kitaplar bu yılın sayılarını şişirmesin. |
| 2026-12-25 | Tamamlama oranı ve güncel seri tüm zamanlar için; yıllık hedef yalnızca bu yıl için gösterilir. Seri, dün girilmişse sürer sayılır. | Yarım bırakılanın tarihi ve geçmiş yılların hedefi saklanmıyor. |
| 2026-12-25 | Seri rozeti en uzun seriye bakar; "Kaşif" sayımına "Diğer" türü girmez. | Geçmiş veriler de sayılsın; "Diğer" ayrı bir tür değil. |
| 2026-12-25 | Arayüz yenilendi: sistemdeki serif yazı tipiyle başlıklar, ikonlu alt menü (geniş ekranda üst menü), kapağı olmayan kitaba yazılı kapak. Dış yazı tipi veya ikon paketi eklenmedi. | Kullanıcı görsel kalitenin artırılmasını istedi; CDN kullanılmıyor. |
| 2026-12-25 | Yönetici paneli `/yonetim/`; giriş allauth üzerinden (aynı hız sınırı). Panelde yalnızca herkese açık yorumlar gizlenip gösterilir; yorum silinmez. | Plan madde 9. |
| 2026-12-25 | Gizlilik sayfasında varsayılan olarak "Marginalia yöneticisi" ve `marginalia@takastudios.com` yazar; `PRIVACY_CONTROLLER`, `PRIVACY_CONTACT` bunları değiştirir. | Kullanıcı adının ve kişisel adresinin görünmesini istemiyor. |
| 2026-12-25 | `security.W005` ve `W021` susturuldu. | `vercel.app` alt alan adları ve ön yükleme listesi bize ait değil. |
| 2026-12-25 | Yedek `dumpdata` ile JSON (`backup` komutu); hata izleme Vercel logları. PWA yalnızca ana ekrana eklenir, çevrimdışı çalışmaz. | Ücretli hizmet istenmiyor; Supabase ücretsiz planda otomatik yedek yok. |
| 2026-12-25 | E-posta değişikliği parola doğrulaması ister; yeni adres bağlantısı açılana kadar eski adres geçerli kalır. Başka hesaptaki adres reddedilir. | Açık kalmış oturumla hesap ele geçirilmesin, yazım hatası hesabı adressiz bırakmasın. |
| 2026-12-25 | İngilizce seçeneği Django gettext ile; çeviri anahtarı Türkçe metin, derlenmiş `django.mo` depoda. Tarayıcı dili yok sayılır, varsayılan Türkçe. | Türkçe görünüm aynen kalsın; yayın ortamında derleme gerekmesin. |
| 2026-12-25 | Dil çerezde ve profilde (bildirim alıcının dilinde yazılır); tema yalnızca cihazda (`localStorage`). | Bildirimi başkasının isteği üretir; tema için migration gerekmez. |
| 2026-12-25 | Ana ekrana ekleme anlatımı yalnızca kayıttan sonraki ilk oturumda bir kez gösterilir. | Kullanıcı isteği; yükleme butonu istemedi. |
