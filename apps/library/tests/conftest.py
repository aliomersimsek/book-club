import pytest

from apps.accounts.models import User
from apps.library import services


@pytest.fixture
def user(db):
    return User.objects.create_user("okur", "okur@example.com", "test-parola-123")


@pytest.fixture
def other(db):
    return User.objects.create_user("diger", "diger@example.com", "test-parola-123")


@pytest.fixture
def make_item(db):
    def make(owner, title="Deneme Kitabı", pages=200, status="want"):
        item, _ = services.add_book(
            owner, status=status, title=title, author_names=["Yazar Bir"], page_count=pages
        )
        return item

    return make
