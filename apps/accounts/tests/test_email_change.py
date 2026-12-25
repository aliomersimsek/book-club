import re

import pytest
from allauth.account.models import EmailAddress
from django.core import mail
from django.urls import reverse

from apps.accounts.models import User

PASSWORD = "cok-gizli-parola-1"


@pytest.fixture
def user(db):
    return User.objects.create_user("ali", "eski@example.com", PASSWORD)


def sign_in(client):
    """Signs in and confirms the password, as the change screen requires."""
    client.post(reverse("account_login"), {"login": "ali", "password": PASSWORD})
    client.post(reverse("account_reauthenticate"), {"password": PASSWORD})


def change_to(client, email):
    return client.post(reverse("account_email"), {"email": email, "action_add": "1"})


def test_old_address_stays_until_the_link_is_opened(client, user):
    sign_in(client)
    change_to(client, "yeni@example.com")
    user.refresh_from_db()
    assert user.email == "eski@example.com"
    assert mail.outbox[-1].to == ["yeni@example.com"]
    assert "yeni@example.com" in client.get(reverse("account_email")).content.decode()

    link = re.search(r"http://testserver(/\S+confirm-email/\S+)", mail.outbox[-1].body).group(1)
    client.logout()
    assert "Adresi onayla" in client.get(link).content.decode()
    client.post(link)
    user.refresh_from_db()
    assert user.email == "yeni@example.com"
    assert list(EmailAddress.objects.values_list("email", flat=True)) == ["yeni@example.com"]


def test_cancelling_keeps_the_old_address(client, user):
    sign_in(client)
    change_to(client, "yeni@example.com")
    client.post(reverse("account_email"), {"email": "yeni@example.com", "action_remove": "1"})
    user.refresh_from_db()
    assert user.email == "eski@example.com"
    assert list(EmailAddress.objects.values_list("email", flat=True)) == ["eski@example.com"]


def test_address_of_another_account_is_refused(client, user):
    User.objects.create_user("veli", "veli@example.com", PASSWORD)
    sign_in(client)
    response = change_to(client, "Veli@example.com")
    assert "başka bir hesapta" in response.content.decode()
    assert not mail.outbox


def test_password_is_asked_first_and_then_the_change_goes_through(client, user):
    client.force_login(user)
    response = change_to(client, "yeni@example.com")
    assert response.status_code == 302
    assert reverse("account_reauthenticate") in response.url
    assert not mail.outbox
    assert "Parolanı doğrula" in client.get(response.url).content.decode()

    client.post(response.url, {"password": PASSWORD})
    assert mail.outbox[-1].to == ["yeni@example.com"]
    user.refresh_from_db()
    assert user.email == "eski@example.com"


def test_reset_done_page_links_to_login(client, db):
    response = client.get(reverse("account_reset_password_from_key_done"))
    assert "Giriş ekranına dön" in response.content.decode()
