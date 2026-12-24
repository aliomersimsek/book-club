import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.accounts.services import AccountError, delete_account
from apps.catalog.models import Author, Book
from apps.clubs.models import Club
from apps.library import services as library
from apps.library.models import UserBook

PASSWORD = "uzun-bir-parola-42"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def user(db, client):
    user = User.objects.create_user("okur", "okur@example.com", PASSWORD)
    client.force_login(user)
    return user


def photo(size=(1200, 800), fmt="JPEG", with_gps=True):
    image = Image.new("RGB", size, "red")
    exif = Image.Exif()
    if with_gps:
        exif[0x8825] = {1: "N", 2: (41.0, 0.0, 0.0)}
        exif[0x0110] = "Secret Camera"
    buffer = io.BytesIO()
    image.save(buffer, fmt, exif=exif)
    return SimpleUploadedFile("photo.jpg", buffer.getvalue(), content_type="image/jpeg")


def test_avatar_is_resized_and_stripped_of_exif(client, user, tmp_path):
    client.post(reverse("avatar"), {"avatar": photo()})
    user.profile.refresh_from_db()
    with Image.open(user.profile.avatar.path) as saved:
        assert max(saved.size) == 512
        assert not saved.getexif()


def test_replacing_and_removing_avatar_deletes_old_files(client, user, tmp_path):
    client.post(reverse("avatar"), {"avatar": photo()})
    client.post(reverse("avatar"), {"avatar": photo()})
    assert len(list((tmp_path / "avatars").iterdir())) == 1
    client.post(reverse("avatar"), {"remove": "1"})
    assert not list((tmp_path / "avatars").iterdir())


@pytest.mark.parametrize("upload", [
    SimpleUploadedFile("x.jpg", b"<script>not an image</script>", content_type="image/jpeg"),
    photo(fmt="GIF", with_gps=False),
])
def test_avatar_rejects_non_images_and_other_formats(client, user, upload):
    upload.seek(0)
    client.post(reverse("avatar"), {"avatar": upload})
    user.profile.refresh_from_db()
    assert not user.profile.avatar


def add(owner, title, **extra):
    item, _ = library.add_book(
        owner, status="want", title=title, author_names=[f"{title} Yazarı"], **extra
    )
    return item


def test_wrong_password_deletes_nothing(client, user):
    client.post(reverse("delete_account"), {"password": "yanlis"})
    assert User.objects.filter(pk=user.pk).exists()


def test_deleting_account_removes_own_data_only(client, user, tmp_path):
    other = User.objects.create_user("diger", "diger@example.com", PASSWORD)
    add(user, "Yalnız Benim")
    add(user, "Ortak", isbn13="9780306406157")
    add(other, "Ortak", isbn13="9780306406157")
    add(other, "Onun")
    client.post(reverse("avatar"), {"avatar": photo()})

    client.post(reverse("delete_account"), {"password": PASSWORD})

    assert not User.objects.filter(username="okur").exists()
    assert "_auth_user_id" not in client.session
    assert sorted(Book.objects.values_list("title", flat=True)) == ["Onun", "Ortak"]
    assert not Author.objects.filter(name="Yalnız Benim Yazarı").exists()
    assert UserBook.objects.filter(user=other).count() == 2
    assert not list((tmp_path / "avatars").iterdir())


def test_club_owner_cannot_delete_account(user):
    Club.objects.create(name="Kulüp", owner=user)
    with pytest.raises(AccountError):
        delete_account(user)
    assert User.objects.filter(pk=user.pk).exists()
