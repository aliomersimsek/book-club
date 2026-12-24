from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.urls import reverse

from config.database import database_config
from config.hosts import vercel_hosts

POOLER = "postgresql://postgres.abc:p%40ss@host.pooler.supabase.com"


def config(**kwargs):
    defaults = {"base_dir": Path("/x"), "use_remote": True, "target": "", "test_url": "",
                "app_url": f"{POOLER}:6543/postgres", "migration_url": f"{POOLER}:5432/postgres"}
    return database_config(**{**defaults, **kwargs})


def test_local_development_ignores_supabase_urls():
    assert config(use_remote=False)["ENGINE"].endswith("sqlite3")


def test_app_uses_transaction_pooler_without_prepared_statements():
    database = config()
    assert (database["PORT"], database["PASSWORD"]) == ("6543", "p@ss")
    assert database["DISABLE_SERVER_SIDE_CURSORS"] is True
    assert database["CONN_MAX_AGE"] == 0
    assert database["OPTIONS"]["prepare_threshold"] is None
    assert database["OPTIONS"]["sslmode"] == "require"


def test_migrations_use_session_pooler():
    assert config(target="migration")["PORT"] == "5432"


def test_missing_url_fails_loudly():
    with pytest.raises(ImproperlyConfigured):
        config(app_url="")


@pytest.mark.filterwarnings("ignore:Overriding setting DATABASES")
def test_seed_demo_refuses_a_remote_database(settings, db):
    settings.DEBUG = True
    settings.DATABASES = {"default": config()}
    with pytest.raises(CommandError, match="uzak"):
        call_command("seed_demo")


def test_healthz_is_public(client, db):
    response = client.get(reverse("healthz"))
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_vercel_addresses_are_accepted_exactly():
    environ = {"VERCEL_URL": "app-abc123-team.vercel.app",
               "VERCEL_PROJECT_PRODUCTION_URL": "app.vercel.app", "VERCEL_BRANCH_URL": ""}
    assert vercel_hosts(environ) == ["app-abc123-team.vercel.app", "app.vercel.app"]
    assert vercel_hosts({}) == []
