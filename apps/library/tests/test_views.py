import pytest
from django.core.management import CommandError, call_command
from django.urls import reverse

from apps.accounts.models import User
from apps.library.models import UserBook

ACTIONS = [
    ("update_progress", {"page": 10}),
    ("update_status", {"status": "finished"}),
    ("update_page_count", {"page_count": 10}),
    ("update_rating", {"rating": 5}),
    ("update_review", {"review": "x", "review_visibility": "public"}),
    ("update_finished_date", {"finished_year": 2020}),
]


def test_other_users_detail_is_404(client, user, other, make_item):
    item = make_item(user)
    client.force_login(other)
    assert client.get(reverse("book_detail", args=[item.pk])).status_code == 404


@pytest.mark.parametrize("name,data", ACTIONS)
def test_other_users_record_cannot_be_changed(client, user, other, make_item, name, data):
    item = make_item(user, status="reading")
    before = UserBook.objects.values().get(pk=item.pk)
    client.force_login(other)
    assert client.post(reverse(name, args=[item.pk]), data).status_code == 404
    assert UserBook.objects.values().get(pk=item.pk) == before


def test_other_users_books_are_not_listed(client, user, other, make_item):
    make_item(user, title="Gizli Kitap", status="reading")
    client.force_login(other)
    for url in [reverse("home"), reverse("library")]:
        assert "Gizli Kitap" not in client.get(url).content.decode()


@pytest.mark.parametrize("name", ["home", "library", "add_book", "assistant", "clubs",
                                  "club_detail", "notifications", "stats", "profile"])
def test_screens_need_login_and_render(client, user, name):
    response = client.get(reverse(name))
    assert response.status_code == 302
    assert reverse("account_login") in response.url
    client.force_login(user)
    assert client.get(reverse(name)).status_code == 200


def test_signup_creates_profile(client, db):
    response = client.post(reverse("account_signup"), {
        "username": "yeni", "email": "yeni@example.com",
        "password1": "uzun-bir-parola-42", "password2": "uzun-bir-parola-42",
    })
    assert response.status_code == 302
    assert User.objects.get(username="yeni").profile


def test_add_read_progress_finish_rate_flow(client, user):
    client.force_login(user)
    response = client.post(reverse("add_book"), {
        "title": "Akış Kitabı", "authors": "Bir Yazar", "page_count": 120, "status": "want",
    })
    item = UserBook.objects.get(user=user)
    assert response.url == reverse("book_detail", args=[item.pk])

    client.post(reverse("update_status", args=[item.pk]), {"status": "reading"})
    htmx = {"HX-Request": "true"}
    url = reverse("update_progress", args=[item.pk])
    assert "%50" in client.post(url, {"page": 60}, headers=htmx).content.decode()
    assert "daha büyük" in client.post(url, {"page": 121}, headers=htmx).content.decode()
    assert "Bitirdin mi?" in client.post(url, {"page": 120}, headers=htmx).content.decode()
    client.post(reverse("update_status", args=[item.pk]), {"status": "finished"})
    client.post(reverse("update_rating", args=[item.pk]), {"rating": 5})

    item.refresh_from_db()
    assert (item.status, item.percent, item.rating) == ("finished", 100, 5)


def test_invalid_isbn_is_rejected(client, user):
    client.force_login(user)
    response = client.post(reverse("add_book"), {
        "title": "K", "authors": "Y", "isbn": "9780000000001", "status": "want",
    })
    assert "Geçersiz ISBN" in response.content.decode()
    assert not UserBook.objects.exists()


def test_review_is_escaped(client, user, make_item):
    item = make_item(user)
    client.force_login(user)
    client.post(reverse("update_review", args=[item.pk]),
                {"review": "<script>x</script>", "review_visibility": "private"})
    page = client.get(reverse("book_detail", args=[item.pk])).content.decode()
    assert "<script>x" not in page


def test_seed_demo_needs_debug_and_is_repeatable(db, settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
    settings.DEBUG = True
    call_command("seed_demo")
    call_command("seed_demo")
    from apps.catalog.models import Book
    from apps.clubs.models import Club
    assert (User.objects.count(), Book.objects.count(), Club.objects.count()) == (3, 30, 1)
