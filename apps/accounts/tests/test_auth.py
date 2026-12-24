import re

import pytest
from django.core import mail
from django.core.cache import cache
from django.urls import reverse

from apps.accounts.models import User

PASSWORD = "uzun-bir-parola-42"


@pytest.fixture
def user(db):
    cache.clear()
    return User.objects.create_user("okur", "okur@example.com", PASSWORD)


def is_logged_in(client):
    return "_auth_user_id" in client.session


@pytest.mark.parametrize("login", ["okur", "okur@example.com"])
def test_login_with_username_or_email(client, user, login):
    response = client.post(reverse("account_login"), {"login": login, "password": PASSWORD})
    assert response.status_code == 302
    assert is_logged_in(client)


def test_signup_requires_email(client, db):
    data = {"username": "yeni", "password1": PASSWORD, "password2": PASSWORD}
    assert client.post(reverse("account_signup"), data).status_code == 200
    assert not User.objects.exists()


def test_password_reset_by_email(client, user, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    client.post(reverse("account_reset_password"), {"email": user.email})
    link = re.search(r"https?://testserver(\S+)", mail.outbox[0].body).group(1)
    form_url = client.get(link).url
    client.post(form_url, {"password1": "yepyeni-parola-77", "password2": "yepyeni-parola-77"})
    user.refresh_from_db()
    assert user.check_password("yepyeni-parola-77")


def test_reset_page_says_when_email_is_off(client, db, settings):
    settings.EMAIL_ENABLED = False
    page = client.get(reverse("account_reset_password")).content.decode()
    assert "kullanılamıyor" in page


def test_repeated_failed_logins_are_blocked(client, user):
    for _ in range(6):
        client.post(reverse("account_login"), {"login": "okur", "password": "yanlis"})
    client.post(reverse("account_login"), {"login": "okur", "password": PASSWORD})
    assert not is_logged_in(client)
