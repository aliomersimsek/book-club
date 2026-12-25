"""Book club rules (project plan section 6.5)."""

import secrets
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F
from django.urls import reverse
from django.utils import timezone
from django.utils.text import format_lazy
from django.utils.translation import gettext, gettext_lazy

from apps.accounts.models import User
from apps.library import services as library
from apps.library.models import UserBook
from apps.notifications import services as notifications
from apps.notifications.models import Notification
from apps.stats import badges

from .models import (
    Club,
    ClubReading,
    Invitation,
    Membership,
    ReadingParticipant,
    Suggestion,
    SuggestionRating,
)

INVITE_DAYS = 7
Role = Membership.Role


class ClubError(Exception):
    """A rule violation with a message that can be shown to the user."""


def display_name(user):
    profile = getattr(user, "profile", None)
    return (profile.display_name if profile else "") or user.username


# --- clubs and members ------------------------------------------------------


@transaction.atomic
def create_club(owner, name, description=""):
    club = Club.objects.create(owner=owner, name=name, description=description)
    Membership.objects.create(club=club, user=owner, role=Role.OWNER)
    return club


def _drop_member(club, user):
    SuggestionRating.objects.filter(suggestion__club=club, user=user).delete()
    ReadingParticipant.objects.filter(club_reading__club=club, user=user).delete()
    Membership.objects.filter(club=club, user=user).delete()


@transaction.atomic
def leave(club, user):
    if club.owner_id == user.pk:
        raise ClubError(gettext("Ayrılmadan önce yöneticiliği devret veya kulübü sil."))
    _drop_member(club, user)


@transaction.atomic
def remove_member(club, user):
    if club.owner_id == user.pk:
        raise ClubError(gettext("Kulübün yöneticisi çıkarılamaz."))
    _drop_member(club, user)
    # Otherwise the removed member could walk straight back in with a link they kept.
    club.invitations.filter(invited_user__isnull=True, status=Invitation.Status.PENDING).update(
        status=Invitation.Status.CANCELLED, updated_at=timezone.now()
    )


@transaction.atomic
def transfer_ownership(club, new_owner):
    member = club.memberships.filter(user=new_owner).first()
    if member is None or new_owner.pk == club.owner_id:
        raise ClubError(gettext("Yöneticilik yalnızca başka bir üyeye devredilebilir."))
    club.memberships.filter(user=club.owner_id).update(role=Role.MEMBER)
    member.role = Role.OWNER
    member.save(update_fields=["role", "updated_at"])
    club.owner = new_owner
    club.save(update_fields=["owner", "updated_at"])
    badges.award(new_owner)


@transaction.atomic
def delete_club(club):
    Notification.objects.filter(url=reverse("club_detail", args=[club.pk])).delete()
    club.delete()


# --- invitations ------------------------------------------------------------


def open_invitations():
    return Invitation.objects.filter(
        status=Invitation.Status.PENDING, expires_at__gt=timezone.now()
    )


def _invitation(club, by, invited_user=None):
    return Invitation.objects.create(
        club=club,
        invited_by=by,
        invited_user=invited_user,
        token=secrets.token_urlsafe(32),
        expires_at=timezone.now() + timedelta(days=INVITE_DAYS),
    )


def create_link(club, by):
    return _invitation(club, by)


@transaction.atomic
def invite_user(club, by, username):
    user = User.objects.filter(username__iexact=username.strip(), is_active=True).first()
    if user is None:
        raise ClubError(gettext("Bu kullanıcı adıyla biri bulunamadı."))
    if club.memberships.filter(user=user).exists():
        raise ClubError(gettext("Bu kişi zaten üye."))
    if open_invitations().filter(club=club, invited_user=user).exists():
        raise ClubError(gettext("Bu kişiye zaten davet gönderildi."))
    invitation = _invitation(club, by, user)
    notifications.notify(
        user,
        kind="invitation",
        dedupe_key=f"invitation:{invitation.pk}",
        title=gettext_lazy("Kulüp daveti"),
        body=format_lazy(
            gettext_lazy("{name} seni {club} kulübüne davet etti."),
            name=display_name(by),
            club=club.name,
        ),
        url=reverse("clubs"),
    )
    return invitation


def cancel_invitation(invitation):
    invitation.status = Invitation.Status.CANCELLED
    invitation.save(update_fields=["status", "updated_at"])


@transaction.atomic
def join(invitation, user):
    Membership.objects.get_or_create(club=invitation.club, user=user)
    if invitation.invited_user_id:
        invitation.status = Invitation.Status.ACCEPTED
        invitation.save(update_fields=["status", "updated_at"])
    badges.award(invitation.club.owner)
    return invitation.club


def decline(invitation):
    invitation.status = Invitation.Status.DECLINED
    invitation.save(update_fields=["status", "updated_at"])


# --- common book ------------------------------------------------------------


def active_reading(club):
    return (
        club.readings.filter(status=ClubReading.Status.ACTIVE)
        .select_related("book")
        .prefetch_related("book__authors")
        .first()
    )


def readings_for(user):
    """The common book of every club the user belongs to."""
    return (
        ClubReading.objects.filter(
            status=ClubReading.Status.ACTIVE, club__memberships__user=user
        )
        .select_related("club", "book")
        .order_by("club__name", "pk")
    )


@transaction.atomic
def set_book(club, book, target_date=None):
    """Make `book` the common book, closing the previous one."""
    current = active_reading(club)
    if current and current.book_id == book.pk:
        current.target_date = target_date
        current.save(update_fields=["target_date", "updated_at"])
        return current
    if current:
        current.status = ClubReading.Status.COMPLETED
        current.save(update_fields=["status", "updated_at"])
    reading = ClubReading.objects.create(
        club=club, book=book, started_on=timezone.localdate(), target_date=target_date
    )
    club.suggestions.filter(book=book, status=Suggestion.Status.OPEN).update(
        status=Suggestion.Status.SELECTED, updated_at=timezone.now()
    )
    for member in club.memberships.exclude(user=club.owner_id).select_related("user"):
        notifications.notify(
            member.user,
            kind="club_book",
            dedupe_key=f"reading:{reading.pk}",
            title=gettext_lazy("Yeni ortak kitap"),
            body=f"{club.name}: {book.title}",
            url=reverse("club_detail", args=[club.pk]),
        )
    return reading


@transaction.atomic
def start_reading(reading, user):
    """Link the member's own record of this book (any edition), shelving it if needed."""
    book = reading.book
    user_book = library.find_shelved(
        user, book.title, [author.name for author in book.authors.all()], book.isbn13
    )
    if user_book is None:
        user_book, _ = library.shelve(user, book, UserBook.Status.READING)
    elif user_book.status in (UserBook.Status.WANT, UserBook.Status.ABANDONED):
        library.change_status(user_book, UserBook.Status.READING)
    ReadingParticipant.objects.update_or_create(
        club_reading=reading, user=user, defaults={"user_book": user_book}
    )
    badges.award(user)
    return user_book


def progress_board(club, reading):
    """Only the percentage of the common book; nothing else from anyone's library."""
    participants = {
        item.user_id: item
        for item in reading.participants.select_related("user_book__book")
    }
    rows = []
    for member in club.memberships.select_related("user__profile").order_by("created_at", "pk"):
        participant = participants.get(member.user_id)
        record = participant.user_book if participant else None
        percent, state = None, gettext("Henüz başlamadı")
        if record and record.status == UserBook.Status.ABANDONED:
            state = gettext("Yarım bıraktı")
        elif record and record.status != UserBook.Status.WANT:
            percent, state = record.percent, gettext("Okuyor")
        rows.append({
            "user": member.user,
            "name": display_name(member.user),
            "percent": percent,
            "state": state,
        })
    return rows


# --- suggestions ------------------------------------------------------------


def suggest(club, user, book, note=""):
    reading = active_reading(club)
    if reading and reading.book_id == book.pk:
        raise ClubError(gettext("Bu kitap zaten kulübün ortak kitabı."))
    try:
        with transaction.atomic():
            return Suggestion.objects.create(club=club, book=book, suggested_by=user, note=note)
    except IntegrityError as error:
        raise ClubError(gettext("Bu kitap zaten önerilmiş.")) from error


def rate(suggestion, user, score):
    if suggestion.suggested_by_id == user.pk:
        raise ClubError(gettext("Kendi önerine puan veremezsin."))
    if suggestion.status != Suggestion.Status.OPEN or score not in range(1, 6):
        raise ClubError(gettext("Bu öneriye puan verilemiyor."))
    SuggestionRating.objects.update_or_create(
        suggestion=suggestion, user=user, defaults={"score": score}
    )


def suggestions(club, user):
    """Open suggestions: highest average first, then most votes."""
    items = list(
        club.suggestions.filter(status=Suggestion.Status.OPEN)
        .annotate(average=Avg("ratings__score"), votes=Count("ratings"))
        .order_by(F("average").desc(nulls_last=True), "-votes", "created_at", "pk")
        .select_related("book", "suggested_by__profile")
        .prefetch_related("book__authors")
    )
    mine = dict(
        SuggestionRating.objects.filter(user=user, suggestion__in=items)
        .values_list("suggestion_id", "score")
    )
    for item in items:
        item.my_score = mine.get(item.pk)
        item.by = display_name(item.suggested_by)
        item.is_mine = item.suggested_by_id == user.pk
    return items


def archive(suggestion):
    suggestion.status = Suggestion.Status.ARCHIVED
    suggestion.save(update_fields=["status", "updated_at"])
