from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog import services as catalog
from apps.clubs import meetings
from apps.clubs import services as clubs
from apps.library import services as library
from apps.library.models import UserBook
from apps.notifications import services as notifications
from apps.notifications.models import Notification


def make_user(name, **fields):
    return User.objects.create_user(name, f"{name}@example.com", "parola-deneme-12", **fields)


def add(owner, title, status="reading", **fields):
    book = catalog.create_book(title=title, author_names=[f"{title} yazarı"], page_count=100)
    item, _ = library.shelve(owner, book, status)
    if fields:
        UserBook.objects.filter(pk=item.pk).update(**fields)
    return item


def join(club, user):
    clubs.join(clubs.create_link(club, club.owner), user)


@pytest.fixture
def owner(db):
    return make_user("kurucu")


@pytest.fixture
def club(owner):
    return clubs.create_club(owner, "Okurlar")


# --- access -----------------------------------------------------------------


def test_outsiders_get_404_on_every_club_address(client, club, owner):
    member = make_user("uye")
    join(club, member)
    reading = add(owner, "Ortak")
    clubs.set_book(club, reading.book)
    suggestion = clubs.suggest(club, member, add(member, "Öneri").book)
    invitation = clubs.create_link(club, owner)
    client.force_login(make_user("yabanci"))
    plain = ["club_detail", "start_club_reading", "set_club_book", "save_meeting",
             "cancel_meeting", "add_suggestion", "invite_member", "create_invite_link",
             "leave_club", "delete_club"]
    urls = [reverse(name, args=[club.pk]) for name in plain]
    urls += [reverse(name, args=[club.pk, suggestion.pk])
             for name in ("rate_suggestion", "select_suggestion", "archive_suggestion")]
    urls += [reverse("cancel_invitation", args=[club.pk, invitation.pk])]
    urls += [reverse(name, args=[club.pk, member.pk])
             for name in ("remove_member", "transfer_club")]
    for url in urls:
        assert client.post(url, {"score": 5}).status_code == 404, url
    assert client.post(reverse("answer_invitation", args=[invitation.pk])).status_code == 404
    club.refresh_from_db()
    assert club.owner == owner and club.memberships.count() == 2


def test_members_cannot_use_manager_addresses(client, club, owner):
    member = make_user("uye")
    join(club, member)
    client.force_login(member)
    for name in ("set_club_book", "save_meeting", "cancel_meeting", "invite_member",
                 "create_invite_link", "delete_club"):
        assert client.post(reverse(name, args=[club.pk])).status_code == 403, name


def test_another_users_notification_is_404(client, owner):
    notifications.notify(owner, kind="badge", title="Gizli", url="/profil/", dedupe_key="x")
    client.force_login(make_user("yabanci"))
    pk = Notification.objects.get().pk
    assert client.post(reverse("open_notification", args=[pk])).status_code == 404


# --- admin and moderation ---------------------------------------------------


def test_admin_is_for_staff_only(client, owner):
    url = reverse("admin:library_publicreview_changelist")
    response = client.get(url, follow=True)
    assert response.redirect_chain[-1][0].startswith(reverse("account_login"))
    client.force_login(owner)
    assert client.get(url, follow=True).status_code == 403


def test_staff_can_hide_a_public_review(client, owner):
    reader = make_user("okur")
    mine = add(owner, "Kitap", status="finished")
    theirs, _ = library.shelve(reader, mine.book, "finished")
    library.set_review(theirs, "uygunsuz söz", "public")
    private = add(reader, "Başka", status="finished", review="çok özel")
    client.force_login(owner)
    page = reverse("book_detail", args=[mine.pk])
    assert "uygunsuz söz" in client.get(page).content.decode()

    client.force_login(make_user("yonetici", is_staff=True, is_superuser=True))
    url = reverse("admin:library_publicreview_changelist")
    listing = client.get(url).content.decode()
    assert "uygunsuz söz" in listing and "çok özel" not in listing
    client.post(url, {"action": "hide", "_selected_action": [theirs.pk, private.pk]})
    theirs.refresh_from_db()
    private.refresh_from_db()
    assert theirs.review_hidden and not private.review_hidden

    client.force_login(owner)
    assert "uygunsuz söz" not in client.get(page).content.decode()
    client.force_login(reader)
    assert "yönetici tarafından gizlendi" in client.get(
        reverse("book_detail", args=[theirs.pk])
    ).content.decode()


# --- public pages -----------------------------------------------------------


@pytest.mark.django_db
def test_privacy_and_manifest_open_without_signing_in(client, settings):
    settings.PRIVACY_CONTROLLER = "Örnek Sorumlu"
    settings.PRIVACY_CONTACT = "iletisim@example.com"
    page = client.get(reverse("privacy")).content.decode()
    assert "Örnek Sorumlu" in page and "iletisim@example.com" in page
    data = client.get(reverse("manifest")).json()
    assert data["name"] == settings.APP_NAME and data["display"] == "standalone"
    assert [icon["sizes"] for icon in data["icons"]] == ["192x192", "512x512"]


# --- queries must not grow with the amount of data --------------------------


def grow(owner, club, start, count):
    for index in range(start, start + count):
        add(owner, f"Okunan {index}")
        item = add(owner, f"Biten {index}", status="finished", finished_year=2026, rating=4)
        reader = make_user(f"okur{index}")
        theirs, _ = library.shelve(reader, item.book, "finished")
        library.set_review(theirs, f"yorum {index}", "public")
        join(club, reader)
        clubs.suggest(club, reader, add(reader, f"Öneri {index}").book)
        other = clubs.create_club(reader, f"Kulüp {index}")
        join(other, owner)
        clubs.set_book(other, item.book)
        meetings.save(other, timezone.now() + timedelta(days=3))


def count_queries(client, url):
    with CaptureQueriesContext(connection) as context:
        assert client.get(url).status_code == 200
    return len(context)


def test_pages_do_not_query_more_as_data_grows(client, owner, club):
    first = add(owner, "İlk", status="finished")
    clubs.set_book(club, first.book)
    grow(owner, club, 0, 1)
    client.force_login(owner)
    urls = {
        "home": reverse("home"),
        "library": reverse("library") + "?tab=finished",
        "book": reverse("book_detail", args=[first.pk]),
        "clubs": reverse("clubs"),
        "club": reverse("club_detail", args=[club.pk]),
        "notifications": reverse("notifications"),
        "stats": reverse("stats"),
        "profile": reverse("profile"),
    }
    before = {name: count_queries(client, url) for name, url in urls.items()}
    grow(owner, club, 1, 4)
    after = {name: count_queries(client, url) for name, url in urls.items()}
    assert {n: (before[n], after[n]) for n in urls if after[n] > before[n]} == {}


def test_backup_can_be_restored(tmp_path, owner, club):
    item = add(owner, "Yedeklenen", status="finished")
    call_command("backup", dir=str(tmp_path), stdout=StringIO())
    (saved,) = tmp_path.glob("backup-*.json")
    assert saved.stat().st_mode & 0o077 == 0
    library.remove_book(item)
    clubs.delete_club(club)
    User.objects.all().delete()
    call_command("loaddata", str(saved), verbosity=0)
    assert UserBook.objects.get().book.title == "Yedeklenen"
    assert User.objects.get().profile and User.objects.get().owned_clubs.get().name == "Okurlar"
