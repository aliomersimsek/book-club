import pytest


@pytest.fixture(autouse=True)
def isolate(settings, tmp_path, monkeypatch):
    """Tests never reach the network or write into the project folder."""

    def no_network(*args, **kwargs):
        raise OSError("network access is disabled in tests")

    monkeypatch.setattr("urllib.request.urlopen", no_network)
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.GOOGLE_BOOKS_API_KEY = "test-key"


@pytest.fixture(autouse=True)
def clear_cache(request):
    if "db" in request.fixturenames or "client" in request.fixturenames:
        from django.core.cache import cache

        request.getfixturevalue("db")
        cache.clear()
