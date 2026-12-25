import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.isbn import extract_isbn
from apps.library.models import UserBook

ISBN = "9780441013593"


@pytest.mark.parametrize("payload", [
    ISBN,
    "978-0-441-01359-3",
    "ISBN 9780441013593",
    "0441013597",
    "ISBN-10: 0-441-01359-7",
    f"https://example.com/kitap/{ISBN}?ref=qr",
    "https://openlibrary.org/isbn/0441013597",
])
def test_isbn_is_read_from_barcodes_and_qr_text(payload):
    assert extract_isbn(payload) == ISBN


@pytest.mark.parametrize("payload", [
    "",
    "8690000000005",  # an ordinary product barcode
    "9780441013594",  # wrong check digit
    "https://example.com/urun/0441013597",  # ten digits without an ISBN label
    "WIFI:S:ev;T:WPA;P:gizli;;",
])
def test_payloads_without_an_isbn(payload):
    assert extract_isbn(payload) == ""


@pytest.fixture
def user(db, client):
    user = User.objects.create_user("okur", "okur@example.com", "test-parola-123")
    client.force_login(user)
    return user


def test_scanned_isbn_goes_to_search_without_adding_anything(client, user):
    response = client.post(reverse("scan_code"), {"code": ISBN})
    assert response.url == f"{reverse('search_books')}?q={ISBN}"
    assert not UserBook.objects.exists()


def test_code_without_book_information_returns_to_the_scanner(client, user):
    response = client.post(reverse("scan_code"), {"code": "https://example.com"}, follow=True)
    page = response.content.decode()
    assert "Bu kodda kitap bilgisi yok." in page and "tab: 'scan'" in page


def test_scan_endpoint_requires_post_and_login(client, user):
    assert client.get(reverse("scan_code")).status_code == 405
    client.logout()
    assert reverse("account_login") in client.post(reverse("scan_code"), {"code": ISBN}).url


def test_cover_recognition_is_gone_from_the_add_page(client, user):
    page = client.get(reverse("add_book")).content.decode()
    assert "Barkod / QR" in page and "tanıma" not in page and "cdn." not in page
