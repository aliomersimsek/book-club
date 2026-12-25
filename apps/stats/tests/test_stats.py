from datetime import date, timedelta

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog import services as catalog
from apps.catalog.models import Genre
from apps.clubs import services as clubs
from apps.clubs.models import Membership
from apps.library import services as library
from apps.library.models import ProgressLog, UserBook
from apps.notifications.models import Notification
from apps.stats import badges, services
from apps.stats.models import UserBadge


@pytest.fixture
def user(db):
    return User.objects.create_user("okur", "o@example.com", "parola-okur-12")


def record(user, title, status="finished", pages=None, genre=None, author="Yazar", **fields):
    book = catalog.create_book(
        title=title, author_names=[author], page_count=pages,
        genres=Genre.objects.filter(slug=genre),
    )
    return UserBook.objects.create(user=user, book=book, status=status, **fields)


def codes(user):
    return set(UserBadge.objects.filter(user=user).values_list("badge_code", flat=True))


def test_yearly_figures_match_a_hand_count(user):
    record(user, "A", pages=100, genre="roman", author="Ali", rating=5,
           finished_year=2025, finished_month=1)
    record(user, "B", pages=301, genre="roman", author="Ali", rating=4,
           finished_year=2025, finished_month=1)
    record(user, "C", genre="tarih", author="Veli", finished_year=2025)  # no month, no pages
    record(user, "D", pages=999, finished_year=2024, finished_month=3)
    record(user, "E", pages=50)  # no year at all
    record(user, "F", status="abandoned")

    data = services.yearly(user, 2025)
    assert (data["books"], data["pages"], data["unknown_pages"]) == (3, 401, 1)
    assert (data["average_length"], data["average_rating"]) == (201, 4.5)
    assert data["monthly"] == [2] + [0] * 11 and data["unknown_month"] == 1
    assert data["genres"] == [("Roman", 2), ("Tarih", 1)]
    assert data["authors"] == [("Ali", 2), ("Veli", 1)]
    assert data["ratings"] == [(5, 1), (4, 1), (3, 0), (2, 0), (1, 0)]
    overall = services.overall(user)
    assert (overall["completion"], overall["undated"]) == (83, 1)  # 5 of 6


def test_streaks_come_from_progress_entries(user):
    item = record(user, "A", status="reading", pages=500)
    today = timezone.localdate()
    for days_ago in (20, 19, 18, 17, 2, 1):
        ProgressLog.objects.create(
            user_book=item, logged_on=today - timedelta(days=days_ago), from_page=0, to_page=5
        )
    # A correction backwards is not reading.
    ProgressLog.objects.create(user_book=item, logged_on=today, from_page=9, to_page=3)
    days = services.reading_days(user)
    assert (services.longest_streak(days), services.current_streak(days)) == (4, 2)
    assert services.current_streak([date(2000, 1, 1)]) == 0


def test_empty_and_incomplete_data_render(client, user):
    client.force_login(user)
    assert client.get(reverse("stats")).status_code == 200
    record(user, "Sayfasız", finished_year=timezone.localdate().year)
    page = client.get(reverse("stats") + "?yil=abc").content.decode()
    assert "Sayfa sayısı bilinmeyen 1 kitap" in page and "Ayı bilinmeyen: 1" in page


def test_shelving_as_read_leaves_the_date_empty(user):
    book = catalog.create_book(title="Eski", author_names=["Y"], page_count=120)
    item, _ = library.shelve(user, book, "finished")
    assert (item.finished_year, item.finished_month, item.current_page) == (None, None, 120)
    assert not ProgressLog.objects.exists()
    other = catalog.create_book(title="Yeni", author_names=["Y"])
    later, _ = library.shelve(user, other, "want")
    library.change_status(later, "finished")
    assert later.finished_year == timezone.localdate().year


def test_badge_is_given_once_and_announced_once(user):
    item = record(user, "Uzun", status="reading", pages=600)
    library.change_status(item, "finished")
    assert codes(user) == {"first_book", "long_book"}
    library.change_status(item, "reading")
    library.change_status(item, "finished")
    badges.award(user)
    assert UserBadge.objects.count() == 2
    assert Notification.objects.filter(user=user, kind="badge").count() == 2


def test_goal_and_club_badges(user):
    user.profile.yearly_goal = 1
    user.profile.save()
    other = User.objects.create_user("uye", "u@example.com", "parola-uye-12")
    club = clubs.create_club(user, "Okurlar")
    assert "club_founder" not in codes(user)
    link = clubs.create_link(club, user)
    clubs.join(link, other)
    assert "club_founder" in codes(user)
    for index in range(3):
        book = catalog.create_book(title=f"Kulüp {index}", author_names=["Y"], page_count=10)
        clubs.set_book(club, book)
        item = clubs.start_reading(clubs.active_reading(club), user)
        library.change_status(item, "finished")
    assert {"club_finisher", "goal_reached"} <= codes(user)
    assert Membership.objects.count() == 2


def test_backfill_awards_old_data_without_notifications(user):
    for index in range(10):
        record(user, f"K{index}", pages=100)
    call_command("backfill_badges")
    call_command("backfill_badges")
    assert codes(user) == {"first_book", "books_10", "pages_1000"}
    assert not Notification.objects.exists()


def test_profile_shows_own_progress_only(client, user):
    other = User.objects.create_user("baska", "b@example.com", "parola-baska-1")
    record(other, "Onun", pages=600)
    badges.award(other)
    client.force_login(user)
    page = client.get(reverse("profile")).content.decode()
    assert "Kazanıldı" not in page and "0 / 10" in page
