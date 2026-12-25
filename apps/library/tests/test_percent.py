import pytest
from django.urls import reverse

from apps.library import services
from apps.library.models import ProgressLog


@pytest.mark.parametrize(
    "page,total,expected",
    [(0, 200, 0), (50, 200, 25), (1, 3, 33), (2, 3, 67), (1, 200, 1), (200, 200, 100),
     (250, 200, 100)],
)
def test_percent_rounds_and_clamps(user, make_item, page, total, expected):
    item = make_item(user, pages=total)
    item.current_page = page
    assert item.percent == expected


def test_percent_unknown_without_total(user, make_item):
    item = make_item(user, pages=None, status="reading")
    assert item.percent is None
    services.set_page(item, 40)
    assert item.current_page == 40


def test_own_edition_overrides_book_page_count(user, make_item):
    item = make_item(user, pages=200, status="reading")
    services.set_page_count(item, 400)
    services.set_page(item, 100)
    assert item.percent == 25


@pytest.mark.parametrize("page", [-1, 201])
def test_out_of_range_page_is_rejected(user, make_item, page):
    item = make_item(user, status="reading")
    with pytest.raises(services.LibraryError):
        services.set_page(item, page)


def test_override_below_current_page_is_rejected(user, make_item):
    item = make_item(user, status="reading")
    services.set_page(item, 150)
    with pytest.raises(services.LibraryError):
        services.set_page_count(item, 100)


def test_every_change_is_logged_and_last_page_is_reported(user, make_item):
    item = make_item(user, status="reading")
    assert services.set_page(item, 80) is False
    assert services.set_page(item, 60) is False
    assert services.set_page(item, 60) is False
    assert services.set_page(item, 200) is True
    logs = sorted(ProgressLog.objects.values_list("from_page", "to_page"))
    assert logs == [(0, 80), (60, 200), (80, 60)]


def test_finished_book_without_page_count_is_complete(client, user, make_item):
    item = make_item(user, pages=None)
    services.change_status(item, "finished")
    assert item.percent == 100
    client.force_login(user)
    for url in (reverse("book_detail", args=[item.pk]), reverse("library") + "?tab=finished"):
        page = client.get(url).content.decode()
        assert "%100" in page and "toplam sayfa sayısını gir" not in page
