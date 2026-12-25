# Kitaplık

Kitap takibi ve kitap kulübü için mobil öncelikli web uygulaması. Şu an **Faz 1 (altyapı ve giriş)**.
Yerelde çalıştırmak için dış servis ve API anahtarı gerekmez: veri SQLite'ta, dosyalar `media/` içinde kalır.

## Gereksinimler

- [uv](https://docs.astral.sh/uv/) (Python 3.13'ü kendisi bulur veya indirir)

## Kurulum ve çalıştırma

Proje klasöründe sırayla:

```bash
uv sync
```

```bash
echo "DJANGO_DEBUG=true" >> .env.local
```

```bash
uv run python manage.py migrate
```

```bash
uv run python manage.py seed_demo
```

```bash
uv run python manage.py runserver
```

Uygulama <http://localhost:8000> adresinde açılır.

Örnek hesaplar: `ayse`, `mehmet`, `zeynep` (parola: `demo-parola-123`). Yalnızca yerel denemeler
içindir; `seed_demo` `DEBUG` kapalıyken çalışmaz. "Kayıt ol" ile yeni hesap da açılabilir.

## Testler

```bash
uv run pytest
```

```bash
uv run ruff check .
```

Testleri Postgres üzerinde de çalıştırmak için (Docker gerekir):

```bash
docker run -d --rm --name kitaplik-test-pg -e POSTGRES_PASSWORD=test -p 127.0.0.1:55432:5432 postgres:17
```

```bash
TEST_DATABASE_URL=postgresql://postgres:test@127.0.0.1:55432/postgres uv run pytest
```

## Üretim (Supabase ve Vercel)

Değişkenler: [docs/ORTAM_DEGISKENLERI.md](docs/ORTAM_DEGISKENLERI.md). Yerel makine Supabase'e yalnızca
`DB_TARGET` verildiğinde bağlanır. Üretim migration'ı elle ve bilerek çalıştırılır:

```bash
DB_TARGET=migration uv run python manage.py migrate
```

Data API'nin kapalı olduğunu doğrulamak için (`SUPABASE_ANON_KEY` gerekir):

```bash
uv run python scripts/check_data_api.py
```

## Stil dosyasını yeniden derlemek

Derlenmiş `static/css/app.css` depodadır; uygulamayı çalıştırmak için bu adım gerekmez.
Şablonlarda yeni bir Tailwind sınıfı kullanırsan
[Tailwind 4.3.5 bağımsız CLI](https://github.com/tailwindlabs/tailwindcss/releases/tag/v4.3.5)
dosyasını `.tools/` altına indirip çalıştır (Apple Silicon örneği):

```bash
.tools/tailwindcss-macos-arm64 -i static/src/input.css -o static/css/app.css --minify
```

## Gerçek olan ve örnek olan

- **Çalışıyor:** kayıt/giriş (kullanıcı adı veya e-posta), parola sıfırlama ve değiştirme, hesap silme,
  profil fotoğrafı, elle kitap ekleme, dört raf, arama/filtre/sıralama, sayfa ilerlemesi,
  puan, yorum, okuma ayı/yılı, profil ayarları.
- **"Örnek veri" etiketli:** asistan, öneriler, popülerler, barkod/kapak/katalog araması, kulüpler,
  toplantı, bildirimler, istatistik, rozetler.

Gereksinimler: [docs/PROJE_PLANI.md](docs/PROJE_PLANI.md) · İlerleme:
[docs/ILERLEME.md](docs/ILERLEME.md) · Kararlar: [docs/KARARLAR.md](docs/KARARLAR.md)

## Yönetici paneli

Adres: `/yonetim/`. Yalnızca yetkili hesaplar girer. Herkese açık yorumlar buradan gizlenir.
Yetkili hesap oluşturmak (kullanıcı adını ve parolayı sen belirlersin):

```bash
DB_TARGET=migration uv run python manage.py createsuperuser
```

## Yedek

Supabase ücretsiz planında otomatik yedek yoktur. Düzenli olarak elle al:

```bash
DB_TARGET=migration uv run python manage.py backup
```

Dosya `backups/` klasörüne yazılır (git'e girmez). E-posta adresleri ve parola özetleri içerir;
güvenli bir yerde sakla. Yüklenen fotoğraflar (Supabase Storage) bu dosyada yoktur.
Geri yükleme: boş bir veritabanında `migrate`, ardından `loaddata <dosya>`. Dolu veritabanına
yükleme kayıtların üzerine yazar.

## Hata izleme

Ücretli bir hizmet yok. Sunucu hataları Vercel paneli > proje > Logs ekranında görünür.
