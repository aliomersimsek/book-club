import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from config.database import database_config
from config.hosts import vercel_hosts

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env.local")


def env(name, default=""):
    # Empty values count as unset so a copied .env.example keeps the defaults.
    return os.environ.get(name) or default


def env_list(name, default=""):
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


DEBUG = env("DJANGO_DEBUG", "false").lower() in {"1", "true", "yes"}

TESTING = "pytest" in sys.modules

# Hosted deployments run with DEBUG off. Local development runs with DEBUG on and stays on
# SQLite and local files unless DB_TARGET explicitly asks for the remote services.
DB_TARGET = env("DB_TARGET")
HOSTED = not DEBUG and not TESTING
USE_REMOTE = not TESTING and (HOSTED or DB_TARGET in {"app", "migration"})

SECRET_KEY = env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY is required when DJANGO_DEBUG is off.")
    SECRET_KEY = "dev-only-insecure-key"

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
if HOSTED:
    # Every deployment gets its own address, which cannot be listed by hand. Only the exact
    # names Vercel reports are accepted, never a *.vercel.app wildcard.
    ALLOWED_HOSTS += vercel_hosts(os.environ)
    CSRF_TRUSTED_ORIGINS += [f"https://{host}" for host in vercel_hosts(os.environ)]
APP_NAME = env("APP_NAME", "Marginalia")
SITE_URL = env("SITE_URL", "http://localhost:8000")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "allauth",
    "allauth.account",
    "apps.accounts",
    "apps.catalog",
    "apps.library",
    "apps.assistant",
    "apps.clubs",
    "apps.notifications",
    "apps.stats",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.language.LanguageMiddleware",
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "builtins": ["django.templatetags.i18n", "config.templatetags.percent"],
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "config.context_processors.app",
            ],
        },
    },
]

DATABASES = {
    "default": database_config(
        base_dir=BASE_DIR,
        use_remote=USE_REMOTE,
        target=DB_TARGET,
        app_url=env("DATABASE_URL"),
        migration_url=env("MIGRATION_DATABASE_URL"),
        test_url=env("TEST_DATABASE_URL") if TESTING else "",
    )
}
# Shared between serverless instances, unlike the in-memory default; rate limits need that.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
        # The default of 300 rows would cull rate limit counters along with search results.
        "OPTIONS": {"MAX_ENTRIES": 5000},
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
AUTHENTICATION_BACKENDS = ["allauth.account.auth_backends.AuthenticationBackend"]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "home"
ACCOUNT_LOGOUT_REDIRECT_URL = "account_login"
ACCOUNT_LOGIN_METHODS = {"username", "email"}
ACCOUNT_SIGNUP_FIELDS = ["username*", "email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "none"
# The new address only takes over after its link is opened; asking for the password first
# keeps a borrowed session from taking the account.
ACCOUNT_CHANGE_EMAIL = True
ACCOUNT_REAUTHENTICATION_REQUIRED = True
ACCOUNT_FORMS = {"add_email": "apps.accounts.forms.ChangeEmailForm"}
ACCOUNT_EMAIL_SUBJECT_PREFIX = f"[{APP_NAME}] "
if HOSTED:
    # Vercel sets this header itself, so clients cannot spoof it to dodge rate limits.
    ALLAUTH_TRUSTED_CLIENT_IP_HEADER = "x-vercel-forwarded-for"

LANGUAGE_CODE = "tr"
LANGUAGES = [("tr", "Türkçe"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

GOOGLE_BOOKS_API_KEY = env("GOOGLE_BOOKS_API_KEY")

# Shown on the privacy page. A role name and a project address, not anyone's personal details.
PRIVACY_CONTROLLER = env("PRIVACY_CONTROLLER", "Marginalia yöneticisi")
PRIVACY_CONTACT = env("PRIVACY_CONTACT", "marginalia@takastudios.com")

# The site is served from a shared domain (vercel.app): its subdomains and the browser preload
# list are not ours to opt in.
SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

# Uploads: Supabase Storage (S3 protocol) when remote, the local media folder otherwise.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
if USE_REMOTE and env("SUPABASE_BUCKET"):
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "endpoint_url": env("SUPABASE_S3_ENDPOINT"),
            "region_name": env("SUPABASE_S3_REGION"),
            "access_key": env("SUPABASE_S3_ACCESS_KEY"),
            "secret_key": env("SUPABASE_S3_SECRET_KEY"),
            "bucket_name": env("SUPABASE_BUCKET"),
            "addressing_style": "path",
            "signature_version": "s3v4",
            "default_acl": None,
            "file_overwrite": False,
            "querystring_auth": True,
        },
    }

# E-mail: SMTP when configured; printed to the console locally; dropped when hosted without it.
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "noreply@localhost")
EMAIL_ENABLED = bool(EMAIL_HOST) or not HOSTED
if EMAIL_HOST and not TESTING:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
elif HOSTED:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

if HOSTED:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 3600
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# Django only prints errors to the console when DEBUG is on. Send request errors and rejected
# Host headers to the console as well, so they show up in the hosting logs.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        name: {"handlers": ["console"], "level": "ERROR", "propagate": False}
        for name in ("django.request", "django.security.DisallowedHost")
    },
}
