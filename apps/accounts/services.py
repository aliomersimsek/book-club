import uuid

from django.db import transaction
from django.utils.translation import gettext

from apps.catalog.models import Book
from apps.catalog.services import delete_unused_own_books, hand_over_own_books
from config.images import ImageError, reencode

AVATAR_SIZE = 512


class AccountError(Exception):
    """A rule violation with a message that can be shown to the user."""


def set_avatar(profile, upload):
    try:
        content = reencode(upload, AVATAR_SIZE)
    except ImageError as error:
        raise AccountError(str(error)) from error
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
            gettext(
                "Yöneticisi olduğun bir kulüp var. Yöneticiliği devretmeden veya kulübü silmeden "
                "hesabını silemezsin."
            )
        )
    profile = getattr(user, "profile", None)
    avatar = profile.avatar.name if profile else ""
    storage = profile.avatar.storage if profile else None

    with transaction.atomic():
        # Books are settled before the user goes: an ownerless manual book would be shared.
        user.user_books.all().delete()
        user.suggestion_set.all().delete()
        delete_unused_own_books(Book.objects.filter(created_by=user))
        hand_over_own_books(user)
        user.delete()

    if avatar:
        storage.delete(avatar)
