import pytest
from django.utils import timezone

from apps.library import services
from apps.library.models import ProgressLog


def test_reading_sets_start_date_once(user, make_item):
    item = make_item(user)
    assert item.started_on is None
    services.change_status(item, "reading")
    assert item.started_on == timezone.localdate()


def test_finishing_fills_date_page_and_log(user, make_item):
    item = make_item(user, status="reading")
    services.set_page(item, 50)
    services.change_status(item, "finished")
    today = timezone.localdate()
    assert (item.finished_year, item.finished_month) == (today.year, today.month)
    assert item.current_page == 200
    assert ProgressLog.objects.filter(from_page=50, to_page=200).exists()


def test_shelving_an_old_read_logs_no_pages(user, make_item):
    item = make_item(user, status="finished")
    assert item.current_page == 200
    assert not ProgressLog.objects.exists()


def test_abandoned_keeps_page(user, make_item):
    item = make_item(user, status="reading")
    services.set_page(item, 70)
    services.change_status(item, "abandoned")
    services.change_status(item, "reading")
    assert item.current_page == 70


def test_leaving_finished_clears_date_and_keeps_rating(user, make_item):
    item = make_item(user, status="finished")
    services.set_rating(item, 4)
    services.change_status(item, "reading")
    assert (item.finished_year, item.finished_month, item.current_page) == (None, None, 0)
    assert item.rating == 4


@pytest.mark.parametrize("status", ["want", "reading"])
def test_rating_needs_finished_or_abandoned(user, make_item, status):
    item = make_item(user, status=status)
    with pytest.raises(services.LibraryError):
        services.set_rating(item, 5)


@pytest.mark.parametrize("year,month", [(None, None), (2020, None), (2020, 5)])
def test_finished_date_may_be_partial_or_empty(user, make_item, year, month):
    item = make_item(user, status="finished")
    services.set_finished_date(item, year, month)
    assert (item.finished_year, item.finished_month) == (year, month)


def test_finished_date_rejects_future_and_month_without_year(user, make_item):
    item = make_item(user, status="finished")
    today = timezone.localdate()
    next_month = (today.year + today.month // 12, today.month % 12 + 1)
    for year, month in [next_month, (today.year + 1, None), (None, 3)]:
        with pytest.raises(services.LibraryError):
            services.set_finished_date(item, year, month)


def test_same_book_is_not_shelved_twice(user, make_item):
    first = make_item(user, title="İnce Memed")
    again = make_item(user, title="ince memed", status="finished")
    assert first.pk == again.pk
    assert again.status == "want"


def test_manual_books_are_not_shared_between_users(user, other, make_item):
    assert make_item(user).book_id != make_item(other).book_id


def test_search_folds_turkish_case(user, make_item):
    item = make_item(user, title="İçimizdeki Şeytan")
    for query in ["içimizdeki", "İÇİMİZDEKİ", "şeytan", "yazar bir"]:
        assert list(services.shelf(user, "want", query)) == [item]
