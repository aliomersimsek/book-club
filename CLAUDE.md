# CLAUDE.md

Mobil öncelikli kitap takip ve kitap kulübü web uygulaması (geçici ad "Kitaplık"; ad `APP_NAME` ayarından gelir).

Tek gereksinim kaynağı `docs/PROJE_PLANI.md`. Bu dosya yalnızca özettir; ayrıntı için `docs/PROJE_PLANI.md` içindeki ilgili bölümü oku.
Faz durumu: `docs/ILERLEME.md`. Alınan kararlar: `docs/KARARLAR.md`.

## Çalışma kuralları

1. **Aynı anda tek faz.** Faz bitince dur, özet ver, onay bekle. Onay gelmeden sonraki faza geçme.
2. **Her faza planla başla.** Kod yazmadan önce dokunacağın dosyaları ve adımları kısaca listele.
3. **Faz ancak kabul kriterleri sağlanınca biter.** Testleri gerçekten çalıştır, sonucu yaz. Doğrulayamadığın maddeyi "doğrulanmadı" diye işaretle; geçmiş gibi gösterme.
4. **Kapsamı genişletme.** Planda olmayan özelliği ekleme, öneri olarak yaz. Plan belirsizse ve karar geri alması zor bir şeyse sor; değilse makul olanı seç ve `docs/KARARLAR.md` dosyasına bir satır yaz.
5. **Gizli anahtar isteme ve yazma.** Anahtarları kullanıcı `.env.local` dosyasına ve Vercel paneline kendisi girer. Koda, loga, teste veya commit'e anahtar koyma.
6. **Güncel dokümana bak.** Vercel, Supabase, django-allauth ve Claude API ayarlarını hafızadan yazma; resmî dokümandan doğrula.
7. **Geri alınamaz işlemden önce sor:** üretim veritabanında migration, veri silme, üretime deploy.
8. **Dil:** Arayüz ve hata mesajları varsayılan olarak Türkçe, İngilizce seçenek; kod, değişken ve commit mesajları İngilizce. Yeni metin `{% translate %}` / `gettext` ile yazılır, çevirisi `locale/en` içine eklenir.

## Komutlar

Yerelde `.env.local` içinde `DJANGO_DEBUG=true` gerekir.

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver
uv run pytest
uv run ruff check .
uv run python manage.py makemessages -l en --no-location --no-wrap -i '.venv/*' -i '.tools/*' -i 'static/*' -i 'templates/_privacy_*'
uv run python manage.py compilemessages -l en -i .venv   # django.mo da commit edilir
TEST_DATABASE_URL=postgresql://... uv run pytest            # Postgres üzerinde test
DB_TARGET=migration uv run python manage.py migrate          # ÜRETİM; önce kullanıcıya sor
# Şablonlarda yeni Tailwind sınıfı kullanınca (CLI .tools/ altında, bkz. README):
.tools/tailwindcss-macos-arm64 -i static/src/input.css -o static/css/app.css --minify
```

## Mimari özeti

- Python 3.13, Django 5.2 LTS; Django şablonları + HTMX + Alpine.js + Tailwind (ayrı frontend yok).
- Veritabanı: `DEBUG` açıkken SQLite; `DEBUG` kapalıyken (veya `DB_TARGET` verilince) Supabase Postgres (`psycopg` 3). Tek Supabase projesi üretimdir.
- Kimlik: `django-allauth`, kullanıcı adı veya e-posta + şifre (Google girişi yok). Supabase Auth kullanılmaz. `User` ilk migration'dan beri özel model.
- Yayın: Vercel Python runtime. Dosya sistemi kalıcı değil.
- Yapı: `config/` (ayarlar, url), `apps/{accounts,catalog,library,assistant,clubs,notifications,stats}`, `templates/`, `static/`.

## Kod kuralları

- İş kuralları her uygulamanın `services.py` dosyasında; view'lar ince.
- Dış servislere (`google_books`, `open_library`, `claude`) yalnızca kendi istemci modüllerinden eriş.
- Her sorgu oturumdaki kullanıcıyla veya kulüp üyeliğiyle sınırlı; başkasının kaydı 404 döner ve testi yazılır.
- Tüm modellerde `created_at`, `updated_at`. Zamanlar UTC saklanır, `Europe/Istanbul` ile gösterilir.
- Postgres'e özgü alan türlerinden kaçın.
- HTMX, Alpine, Chart.js `static/` altından sunulur (CDN yok). Derlenmiş Tailwind CSS projede durur; derleme Node'a bağlı olmaz.
- Model çıktısı ve kullanıcı içeriği şablonlarda kaçışlanır.
- Test: pytest-django; dış servisler taklit edilir. Lint: ruff.
