from datetime import UTC, datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog import services as catalog
from apps.clubs import meetings, phrases, services
from apps.clubs.models import Meeting, Membership
from apps.library import services as library
from apps.library.models import UserBook
from apps.notifications.models import Notification

# 20:30 UTC on 9 March is 23:30 in Istanbul.
NOW = datetime(2027, 3, 9, 20, 30, tzinfo=UTC)


@pytest.fixture
def clock(monkeypatch):
    state = {"now": NOW}
    monkeypatch.setattr(timezone, "now", lambda: state["now"])
    return state


@pytest.fixture
def owner(db):
    return User.objects.create_user("sahip", "s@example.com", "parola-sahip-1")


@pytest.fixture
def member(db):
    return User.objects.create_user("uye", "u@example.com", "parola-uye-12")


@pytest.fixture
def club(owner, member):
    club = services.create_club(owner, "Okurlar")
    Membership.objects.create(club=club, user=member)
    return club


def post(client, user, name, *args, **data):
    client.force_login(user)
    return client.post(reverse(name, args=args), data)


def titles(user):
    return list(Notification.objects.filter(user=user).order_by("pk")
                .values_list("title", flat=True))


def test_create_change_and_cancel_notify_members(client, clock, club, owner, member):
    post(client, owner, "save_meeting", club.pk, starts_at="2027-03-20T19:30")
    meeting = Meeting.objects.get()
    assert timezone.localtime(meeting.starts_at).hour == 19

    post(client, owner, "save_meeting", club.pk, starts_at="2027-03-20T19:30")
    assert titles(member) == ["Yeni toplantı"]

    clock["now"] += timedelta(minutes=1)
    post(client, owner, "save_meeting", club.pk, starts_at="2027-03-27T19:30")
    assert Meeting.objects.count() == 1
    assert meetings.days_left(meetings.upcoming(club)) == 18

    post(client, owner, "cancel_meeting", club.pk)
    assert meetings.upcoming(club) is None and not meetings.cards_for(member)
    assert titles(member) == ["Yeni toplantı", "Toplantı güncellendi", "Toplantı iptal edildi"]
    assert not titles(owner)


def test_past_time_is_rejected(client, clock, club, owner):
    post(client, owner, "save_meeting", club.pk, starts_at="2027-03-09T23:00")
    assert not Meeting.objects.exists()


def test_days_are_counted_on_the_istanbul_calendar(clock, club):
    # 00:30 on 11 March in Istanbul is still 10 March in UTC.
    meeting = meetings.save(club, datetime(2027, 3, 10, 21, 30, tzinfo=UTC))
    assert meetings.days_left(meeting) == 2
    clock["now"] = NOW + timedelta(hours=1)  # now 10 March in Istanbul
    assert meetings.days_left(meeting) == 1


def test_meeting_leaves_the_screen_the_day_after(clock, club, member):
    meetings.save(club, NOW + timedelta(days=1))
    clock["now"] = NOW + timedelta(days=1, minutes=10)  # same day, already started
    assert meetings.cards_for(member)[0]["countdown"] == "Bugün"
    clock["now"] = NOW + timedelta(days=2)
    assert not meetings.cards_for(member)
    later = meetings.save(club, clock["now"] + timedelta(days=5))
    assert list(Meeting.objects.order_by("pk").values_list("status", flat=True)) == [
        "done", "planned"
    ]
    assert meetings.upcoming(club) == later


def test_daily_target_follows_the_members_own_pages(clock, club, member):
    book = catalog.create_book(title="Ortak", author_names=["Yazar"], page_count=200)
    services.set_book(club, book)
    meeting = meetings.save(club, NOW + timedelta(days=10))
    assert "Okumaya başla" in meetings.daily_target(meeting, member)
    record = services.start_reading(services.active_reading(club), member)
    library.set_page(record, 25)
    assert meetings.daily_target(meeting, member) == "Günde 18 sayfayla toplantıya yetişirsin."
    library.change_status(record, UserBook.Status.FINISHED)
    assert "tebrikler" in meetings.daily_target(meeting, member)


def test_only_members_see_it_and_only_the_owner_changes_it(client, clock, club, owner, member):
    meetings.save(club, NOW + timedelta(days=3), "Gizli adres")
    for name in ("save_meeting", "cancel_meeting"):
        assert post(client, member, name, club.pk,
                    starts_at="2027-04-01T19:00").status_code == 403
    outsider = User.objects.create_user("yabanci", "y@example.com", "parola-yabanci-1")
    for name in ("save_meeting", "cancel_meeting"):
        assert post(client, outsider, name, club.pk).status_code == 404
    assert "Gizli adres" not in client.get(reverse("home")).content.decode()
    client.force_login(member)
    assert "Gizli adres" in client.get(reverse("home")).content.decode()
    assert meetings.upcoming(club).location_or_link == "Gizli adres"


def test_location_is_escaped_and_only_web_addresses_link(client, clock, club, member):
    meetings.save(club, NOW + timedelta(days=3), "javascript:alert(1)", "<script>x</script>")
    client.force_login(member)
    page = client.get(reverse("club_detail", args=[club.pk])).content.decode()
    assert 'href="javascript:' not in page and "<script>x" not in page


def test_motivation_matches_progress_and_changes_daily(clock, club, member):
    book = catalog.create_book(title="Ortak", author_names=["Yazar"], page_count=200)
    services.set_book(club, book)
    meeting = meetings.save(club, NOW + timedelta(days=10))
    assert meetings.motivation(meeting, member) in phrases.NOT_STARTED
    record = services.start_reading(services.active_reading(club), member)
    today = meetings.motivation(meeting, member)
    assert today in phrases.READING
    clock["now"] = NOW + timedelta(days=1)
    assert meetings.motivation(meeting, member) != today
    library.change_status(record, UserBook.Status.FINISHED)
    assert meetings.motivation(meeting, member) in phrases.FINISHED
    library.change_status(record, UserBook.Status.ABANDONED)
    assert meetings.motivation(meeting, member) == ""


def test_there_are_at_least_thirty_phrases():
    everything = phrases.NOT_STARTED + phrases.READING + phrases.FINISHED
    assert len(set(everything)) == len(everything) >= 30
