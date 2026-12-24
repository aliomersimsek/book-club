from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


def parse_postgres_url(url):
    parts = urlsplit(url)
    if parts.scheme not in {"postgres", "postgresql"} or not parts.hostname:
        raise ImproperlyConfigured("Database URL must look like postgresql://user:pass@host/name")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parts.path.lstrip("/")),
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname,
        "PORT": str(parts.port or 5432),
    }


def database_config(*, base_dir, use_remote, target, app_url, migration_url, test_url):
    if test_url:
        return parse_postgres_url(test_url)
    if not use_remote:
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": base_dir / "db.sqlite3"}

    name = "MIGRATION_DATABASE_URL" if target == "migration" else "DATABASE_URL"
    url = migration_url if target == "migration" else app_url
    if not url:
        raise ImproperlyConfigured(f"{name} is required.")
    # The transaction pooler has no prepared statements or server-side cursors.
    return {
        **parse_postgres_url(url),
        "CONN_MAX_AGE": 0,
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": {"sslmode": "require", "prepare_threshold": None, "connect_timeout": 10},
    }
