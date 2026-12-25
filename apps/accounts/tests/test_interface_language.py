from django.urls import reverse

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.notifications.services import notify

PASSWORD = "cok-gizli-parola-1"


def test_turkish_is_the_default_even_for_an_english_browser(client, db):
    page = client.get(reverse("account_login"), HTTP_ACCEPT_LANGUAGE="en-US").content.decode()
    assert "Giriş yap" in page


def test_chosen_language_is_remembered_on_the_account(client, db):
    user = User.objects.create_user("ali", "ali@example.com", PASSWORD)
    client.force_login(user)
    client.post(reverse("set_language"), {"language": "en", "next": "/profil/"})
    assert "Appearance" in client.get(reverse("profile")).content.decode()
    user.profile.refresh_from_db()
    assert user.profile.language == "en"

    del client.cookies["django_language"]
    assert "Appearance" in client.get(reverse("profile")).content.decode()


def test_language_switch_does_not_redirect_elsewhere(client, db):
    response = client.post(
        reverse("set_language"), {"language": "en", "next": "https://example.org/"}
    )
    assert response.url == "/"


def test_notifications_use_the_readers_language(db):
    from django.utils.translation import gettext_lazy

    user = User.objects.create_user("ali", "ali@example.com", PASSWORD)
    user.profile.language = "en"
    user.profile.save()
    notify(user, kind="badge", dedupe_key="x", title=gettext_lazy("Yeni rozet"))
    assert Notification.objects.get().title == "New badge"
