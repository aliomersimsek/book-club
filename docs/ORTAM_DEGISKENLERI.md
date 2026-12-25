# Ortam değişkenleri rehberi

Değerleri proje kökündeki `.env.local` dosyasına yaz. Dosyada boş satırlar hazır, git bu dosyayı yok sayar.
Değerleri sohbete, koda veya commit'e yapıştırma.

Menü adları 2026-12-24'te resmî dokümanlardan alındı, paneller açılıp denenmedi. Küçük farklar olabilir.

## 1. Django

| Değişken | Yerel değer |
|---|---|
| `DJANGO_DEBUG` | `true` |
| `DJANGO_SECRET_KEY` | Aşağıdaki komutun çıktısı (tek tırnak içine al) |
| `SITE_URL` | `http://localhost:8000` |
| `APP_NAME`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Yerelde boş bırak |

```bash
uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

## 2. Supabase (veritabanı ve dosya)

1. Yeni proje aç. Bölge olarak **Central EU (Frankfurt)** seç (sonradan değiştirilemez; genel "Europe" seçeneğini kullanma).
2. Veritabanı parolasını yalnızca harf ve rakamdan, uzun seç ve sakla. Özel karakter kullanırsan adreste kodlaman gerekir.
3. Üstteki **Connect** düğmesi:
   - **Transaction pooler** (port 6543) adresini `DATABASE_URL` olarak yaz.
   - **Session pooler** (port 5432) adresini `MIGRATION_DATABASE_URL` olarak yaz. Bu yalnızca yerelde durur.
   - Adresteki `[YOUR-DATABASE-PASSWORD]` yerine parolanı koy.
4. **Integrations > Data API** altında **Enable Data API** seçeneğini kapat.
5. **Storage > New bucket**: bir ad ver, bucket **private** kalsın. Adı `SUPABASE_BUCKET`.
6. Storage ayarlarındaki S3 bölümünde S3 protokolünü etkinleştir ve **New access key** ile anahtar üret:
   - `SUPABASE_S3_ENDPOINT`: `https://<project_ref>.storage.supabase.co/storage/v1/s3`
   - `SUPABASE_S3_REGION`: sayfada gösterilen değer
   - `SUPABASE_S3_ACCESS_KEY`, `SUPABASE_S3_SECRET_KEY`: gizli anahtar bir kez gösterilir

## 3. Google ile giriş (ertelendi)

[Google Cloud Console](https://console.cloud.google.com/) içinde bir proje oluştur.

1. **Google Auth platform > Branding > Get Started**: uygulama adı, destek e-postası, **Audience: External**, iletişim e-postası.
2. **Google Auth platform > Clients > Create Client**, tür **Web application**.
3. **Authorized redirect URIs** (sondaki `/` dahil, birebir):
   - `http://localhost:8000/accounts/google/login/callback/`
   - `http://127.0.0.1:8000/accounts/google/login/callback/`
   - Vercel adresi belli olunca: `https://<uygulama>.vercel.app/accounts/google/login/callback/`
4. **Authorized JavaScript origins**: aynı adreslerin yolsuz hali (`http://localhost:8000` gibi).
5. Client ID → `GOOGLE_OAUTH_CLIENT_ID`, Client secret → `GOOGLE_OAUTH_CLIENT_SECRET` (bir kez tam gösterilir).

Yalnızca ad ve e-posta istendiği için test kullanıcısı eklemen gerekmez.

## 4. E-posta (SMTP)

Alan adın olmadığı için en basit yol Gmail uygulama şifresi. Google hesabında 2 adımlı doğrulama açık olmalı.
[Uygulama şifreleri](https://myaccount.google.com/apppasswords) sayfasında 16 karakterlik şifre üret.

| Değişken | Değer |
|---|---|
| `EMAIL_HOST` | `smtp.gmail.com` |
| `EMAIL_PORT` | `587` |
| `EMAIL_HOST_USER` | Gmail adresin |
| `EMAIL_HOST_PASSWORD` | Uygulama şifresi (boşluksuz) |
| `DEFAULT_FROM_EMAIL` | Gmail adresin |

Hatırlatma e-postalarında gönderen olarak bu adres görünür. İstemezsen ayrı bir Gmail hesabı aç.

## 5. GitHub ve Vercel

Yayın adımı Faz 1 kodu hazır olunca yapılır.

1. Kişisel GitHub hesabında depo aç (Vercel Hobby, organizasyona ait özel depoyu yayınlayamaz).
2. Vercel'de **New Project** ile depoyu içe aktar.
3. **Environment Variables** bölümüne değişkenleri gir. Üretim değerlerini yalnızca **Production** için işaretle; önizleme yayını üretim veritabanına bağlanmamalı. Değişiklikten sonra yeniden yayınla.
4. **Settings > Functions > Function Regions**: `fra1` (Frankfurt).

Vercel'e ayrıca girilecekler: `DATABASE_URL` (6543), beş `SUPABASE_S3_*`/`SUPABASE_BUCKET` satırı ve varsa e-posta satırları. `DB_TARGET`, `TEST_DATABASE_URL` ve `SUPABASE_ANON_KEY` girilmez.

Vercel'de **Enable access to System Environment Variables** açık olmalı; uygulama deploy adreslerini buradan öğrenir.

Vercel'de farklı olanlar: `DJANGO_DEBUG` boş, `DJANGO_SECRET_KEY` yeni üretilmiş, `ALLOWED_HOSTS=<uygulama>.vercel.app`,
`CSRF_TRUSTED_ORIGINS=https://<uygulama>.vercel.app`, `SITE_URL` aynı adres, `MIGRATION_DATABASE_URL` girilmez.

## 6. Google Books (Faz 2)

1. **APIs & Services > Library**: "Books API" → **Enable**.
2. **APIs & Services > Credentials > Create credentials > API key**.
3. **API restrictions > Restrict key**: yalnızca Books API. **Application restrictions: None** (istek sunucudan gider).
4. Değeri `GOOGLE_BOOKS_API_KEY` olarak yaz.

`ANTHROPIC_API_KEY` ve diğer yapay zekâ değişkenleri Faz 4'te (ücretli; henüz gerekmiyor).
