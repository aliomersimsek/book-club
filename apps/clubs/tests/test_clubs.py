from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import delete_account
from apps.catalog import services as catalog
from apps.catalog.models import Book
from apps.clubs import services
from apps.clubs.models import Club, Invitation, Membership, SuggestionRating
from apps.library import services as library
from apps.library.models import UserBook
from apps.notifications.models import Notification


@pytest.fixture
def owner(db):
    return User.objects.create_user("sahip", "s@example.com", "parola-sahip-1")


@pytest.fixture
def member(db):
    return User.objects.create_user("uye", "u@example.com", "parola-uye-12")


@pytest.fixture
def outsider(db):
    return User.objects.create_user("yabanci", "y@example.com", "parola-yabanci-1")


@pytest.fixture
def club(owner, member):
    club = services.create_club(owner, "Okurlar")
    Membership.objects.create(club=club, user=member)
    return club


def book(title="Ortak", pages=200, **fields):
    return catalog.create_book(title=title, author_names=["Yazar"], page_count=pages, **fields)


def post(client, user, name, *args, **data):
    client.force_login(user)
    return client.post(reverse(name, args=args), data)


# --- invitations ------------------------------------------------------------


def test_link_joins_until_it_expires_or_is_cancelled(client, club, owner, outsider):
    link = services.create_link(club, owner)
    url = reverse("join_link", args=[link.token])
    client.force_login(outsider)
    assert "Kulübe katıl" in client.get(url).content.decode()
    assert not club.memberships.filter(user=outsider).exists()

    link.expires_at = timezone.now() - timedelta(seconds=1)
    link.save()
    assert client.post(url).status_code == 404

    link.expires_at = timezone.now() + timedelta(days=1)
    link.save()
    post(client, owner, "cancel_invitation", club.pk, link.pk)
    client.force_login(outsider)
    assert client.post(url).status_code == 404
    assert not club.memberships.filter(user=outsider).exists()

    fresh = services.create_link(club, owner)
    client.post(reverse("join_link", args=[fresh.token]))
    assert club.memberships.filter(user=outsider).exists()


def test_link_lasts_seven_days(club, owner):
    link = services.create_link(club, owner)
    assert timedelta(days=6, hours=23) < link.expires_at - timezone.now() <= timedelta(days=7)


def test_username_invitation_notifies_and_only_that_user_can_answer(
    client, club, owner, member, outsider
):
    post(client, owner, "invite_member", club.pk, username="YABANCI")
    invitation = Invitation.objects.get()
    assert Notification.objects.get().user == outsider
    assert post(client, member, "answer_invitation", invitation.pk,
                answer="accept").status_code == 404
    client.force_login(member)
    assert client.get(reverse("join_link", args=[invitation.token])).status_code == 404
    post(client, outsider, "answer_invitation", invitation.pk, answer="accept")
    assert club.memberships.filter(user=outsider).exists()


def test_removed_member_cannot_reuse_a_link(client, club, owner, member):
    link = services.create_link(club, owner)
    post(client, owner, "remove_member", club.pk, member.pk)
    client.force_login(member)
    assert client.post(reverse("join_link", args=[link.token])).status_code == 404


# --- access -----------------------------------------------------------------


def test_non_member_gets_404_everywhere(client, club, owner, outsider):
    suggestion = services.suggest(club, owner, book("Öneri"))
    client.force_login(outsider)
    assert client.get(reverse("club_detail", args=[club.pk])).status_code == 404
    for name, args in [
        ("start_club_reading", [club.pk]), ("set_club_book", [club.pk]),
        ("add_suggestion", [club.pk]), ("rate_suggestion", [club.pk, suggestion.pk]),
        ("invite_member", [club.pk]), ("delete_club", [club.pk]), ("leave_club", [club.pk]),
    ]:
        assert client.post(reverse(name, args=args), {"score": 5}).status_code == 404
    assert not SuggestionRating.objects.exists() and Club.objects.exists()


def test_member_cannot_use_owner_actions(client, club, owner, member):
    for name, args in [
        ("set_club_book", [club.pk]), ("invite_member", [club.pk]),
        ("create_invite_link", [club.pk]), ("delete_club", [club.pk]),
        ("remove_member", [club.pk, owner.pk]), ("transfer_club", [club.pk, member.pk]),
    ]:
        assert post(client, member, name, *args).status_code == 403
    assert club.memberships.count() == 2


def test_suggestion_of_another_club_is_404(client, club, owner, outsider):
    other = services.create_club(outsider, "Başka")
    suggestion = services.suggest(other, outsider, book("Onların"))
    assert post(client, owner, "rate_suggestion", club.pk, suggestion.pk,
                score=5).status_code == 404


def test_owner_must_hand_over_before_leaving(client, club, owner, member):
    post(client, owner, "leave_club", club.pk)
    assert club.memberships.filter(user=owner).exists()
    post(client, owner, "transfer_club", club.pk, member.pk)
    post(client, owner, "leave_club", club.pk)
    club.refresh_from_db()
    assert club.owner == member and club.memberships.get().role == "owner"


# --- common book and board --------------------------------------------------


def percents(club):
    reading = services.active_reading(club)
    return {row["user"].username: (row["percent"], row["state"])
            for row in services.progress_board(club, reading)}


def test_board_follows_each_members_own_edition(client, club, owner, member):
    services.set_book(club, book(pages=200))
    own_edition = catalog.create_book(
        title="Ortak", author_names=["Yazar"], page_count=400, created_by=member
    )
    record, _ = library.shelve(member, own_edition, UserBook.Status.WANT)
    assert percents(club)["uye"] == (None, "Henüz başlamadı")

    post(client, member, "start_club_reading", club.pk)
    post(client, owner, "start_club_reading", club.pk)
    post(client, member, "update_progress", record.pk, page=100)
    mine = UserBook.objects.get(user=owner)
    post(client, owner, "update_progress", mine.pk, page=100)
    assert percents(club) == {"uye": (25, "Okuyor"), "sahip": (50, "Okuyor")}
    assert UserBook.objects.filter(user=member).count() == 1

    library.change_status(mine, UserBook.Status.ABANDONED)
    assert percents(club)["sahip"] == (None, "Yarım bıraktı")


def test_board_shows_nothing_else_from_a_library(client, club, owner, member):
    services.set_book(club, book())
    secret, _ = library.shelve(member, book("Gizli Kitap"), UserBook.Status.FINISHED)
    library.set_review(secret, "çok özel not", "private")
    client.force_login(owner)
    page = client.get(reverse("club_detail", args=[club.pk])).content.decode()
    assert "Gizli Kitap" not in page and "çok özel not" not in page


def test_new_common_book_notifies_members_once(club, owner, member):
    first, second = book("Bir"), book("İki")
    services.set_book(club, first)
    services.set_book(club, first)
    assert Notification.objects.filter(user=member).count() == 1
    assert not Notification.objects.filter(user=owner).exists()
    services.set_book(club, second)
    assert Notification.objects.filter(user=member).count() == 2
    assert club.readings.filter(status="active").get().book == second


def test_owner_cannot_pick_a_book_outside_own_library(client, club, owner, member):
    private = book("Üyenin", created_by=member)
    library.shelve(member, private, UserBook.Status.WANT)
    post(client, owner, "set_club_book", club.pk, book=private.pk)
    post(client, owner, "add_suggestion", club.pk, book=private.pk)
    assert not club.readings.exists() and not club.suggestions.exists()


def test_manual_book_is_visible_inside_the_club_only(client, club, owner, member, outsider):
    manual = book("Elle Yazılan", created_by=owner)
    library.shelve(owner, manual, UserBook.Status.WANT)
    post(client, owner, "set_club_book", club.pk, book=manual.pk)
    client.force_login(member)
    assert "Elle Yazılan" in client.get(reverse("club_detail", args=[club.pk])).content.decode()
    client.force_login(outsider)
    for url in [reverse("search_books") + "?q=9780441013593", reverse("discover") + "?ara=1"]:
        assert "Elle Yazılan" not in client.get(url).content.decode()
    assert manual not in Book.objects.visible_to(outsider)


# --- suggestions ------------------------------------------------------------


def test_one_rating_per_member_and_none_for_your_own(client, club, owner, member):
    suggestion = services.suggest(club, owner, book("Öneri"))
    post(client, member, "rate_suggestion", club.pk, suggestion.pk, score=2)
    post(client, member, "rate_suggestion", club.pk, suggestion.pk, score=4)
    post(client, owner, "rate_suggestion", club.pk, suggestion.pk, score=5)
    post(client, member, "rate_suggestion", club.pk, suggestion.pk, score=9)
    assert list(SuggestionRating.objects.values_list("user__username", "score")) == [("uye", 4)]


def test_suggestions_are_ordered_and_can_become_the_common_book(client, club, owner, member):
    low, high, none = (services.suggest(club, owner, book(t)) for t in ("Az", "Çok", "Yok"))
    services.rate(low, member, 2)
    services.rate(high, member, 5)
    assert services.suggestions(club, member) == [high, low, none]
    post(client, owner, "select_suggestion", club.pk, high.pk)
    high.refresh_from_db()
    assert high.status == "selected"
    assert services.active_reading(club).book == high.book


def test_leaving_removes_ratings_but_keeps_suggestions(client, club, owner, member):
    mine = services.suggest(club, member, book("Kalan"))
    theirs = services.suggest(club, owner, book("Puanlanan"))
    services.rate(theirs, member, 5)
    post(client, member, "leave_club", club.pk)
    assert not SuggestionRating.objects.exists()
    assert club.suggestions.filter(pk=mine.pk).exists()


def test_club_text_is_escaped(client, club, owner, member):
    services.suggest(club, owner, book("Öneri"), "<script>x</script>")
    client.force_login(member)
    assert "<script>x" not in client.get(
        reverse("club_detail", args=[club.pk])
    ).content.decode()


# --- notifications and account deletion -------------------------------------


def test_notifications_belong_to_their_user(client, club, owner, member):
    services.set_book(club, book())
    item = Notification.objects.get()
    assert post(client, owner, "open_notification", item.pk).status_code == 404
    response = post(client, member, "open_notification", item.pk)
    assert response.url == reverse("club_detail", args=[club.pk])
    item.refresh_from_db()
    assert item.read_at


def test_deleting_a_clubs_owner_data_never_publishes_manual_books(club, owner, member, outsider):
    # A shared entry with the same ISBN must not make the deletion fail either.
    book("Ortak katalog", isbn13="9780441013593")
    manual = book("Üyenin kitabı", created_by=member, isbn13="9780441013593")
    library.shelve(member, manual, UserBook.Status.WANT)
    services.set_book(club, manual)
    services.start_reading(services.active_reading(club), owner)

    delete_account(member)

    manual.refresh_from_db()
    assert manual.created_by == owner
    assert manual not in Book.objects.visible_to(outsider)
    assert not User.objects.filter(username="uye").exists()
