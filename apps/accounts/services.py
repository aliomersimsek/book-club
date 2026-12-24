import io
import uuid

from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageOps

from apps.catalog.models import Author, Book

AVATAR_SIZE = 512


class AccountError(Exception):
    """A rule violation with a message that can be shown to the user."""


def _reencode(upload):
    """Return a fresh JPEG: applies the orientation, then drops EXIF (including location)."""
    try:
        upload.seek(0)
        with Image.open(upload) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise AccountError("Fotoğraf okunamadı.") from error
    image.thumbnail((AVATAR_SIZE, AVATAR_SIZE))
    flat = Image.new("RGB", image.size, "white")
    flat.paste(image, mask=image)
    buffer = io.BytesIO()
    flat.save(buffer, "JPEG", quality=85)
    return ContentFile(buffer.getvalue())


def set_avatar(profile, upload):
    content = _reencode(upload)
    old = profile.avatar.name
    profile.avatar.save(f"{uuid.uuid4().hex}.jpg", content)
    if old:
        profile.avatar.storage.delete(old)


def remove_avatar(profile):
    if profile.avatar:
        profile.avatar.delete()


def delete_account(user):
    """Erase the user's personal data. Catalog books others rely on are kept."""
    if user.owned_clubs.exists():
        raise AccountError(
            "Sahibi olduğun bir kulüp var. Sahipliği devretmeden veya kulübü silmeden "
            "hesabını silemezsin."
        )
    profile = getattr(user, "profile", None)
    avatar = profile.avatar.name if profile else ""
    storage = profile.avatar.storage if profile else None

    with transaction.atomic():
        own_books = list(Book.objects.filter(created_by=user).values_list("pk", flat=True))
        user.delete()
        unused = Book.objects.filter(
            pk__in=own_books, user_books__isnull=True, clubreading__isnull=True
        )
        author_ids = list(Author.objects.filter(books__in=unused).values_list("pk", flat=True))
        Book.objects.filter(pk__in=list(unused.values_list("pk", flat=True))).delete()
        Author.objects.filter(pk__in=author_ids, books__isnull=True).delete()

    if avatar:
        storage.delete(avatar)
