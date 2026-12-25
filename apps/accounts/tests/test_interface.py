from django.urls import reverse

PASSWORD = "cok-gizli-parola-1"


def test_home_screen_instructions_show_once_after_sign_up(client, db):
    response = client.post(
        reverse("account_signup"),
        {
            "username": "yeni",
            "email": "yeni@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        },
        follow=True,
    )
    assert 'id="install-help"' in response.content.decode()
    assert 'id="install-help"' not in client.get(reverse("home")).content.decode()

    client.logout()
    client.post(reverse("account_login"), {"login": "yeni", "password": PASSWORD})
    assert 'id="install-help"' not in client.get(reverse("home")).content.decode()
