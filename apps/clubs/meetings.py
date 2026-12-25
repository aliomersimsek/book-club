"""Club meetings, the countdown and the daily page target (project plan section 6.6)."""

from datetime import datetime, time

from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.functional import lazy
from django.utils.text import format_lazy
from django.utils.translation import gettext, gettext_lazy

from apps.library.models import UserBook
from apps.notifications import services as notifications

from . import phrases
from .models import ClubReading, Meeting, ReadingParticipant
from .services import ClubError, active_reading

Status = Meeting.Status


def _today_starts():
    """Midnight of the current day in Istanbul."""
    return timezone.make_aware(datetime.combine(timezone.localdate(), time.min))


def _planned():
    # A meeting stays "upcoming" for the whole of its day.
    return Meeting.objects.filter(status=Status.PLANNED, starts_at__gte=_today_starts())


def upcoming(club):
    return _planned().filter(club=club).first()


def days_left(meeting):
    return (timezone.localtime(meeting.starts_at).date() - timezone.localdate()).days


def _when(moment):
    return date_format(timezone.localtime(moment), "j E Y, H:i")


def _tell_members(meeting, title, event):
    club = meeting.club
    for member in club.memberships.exclude(user=club.owner_id).select_related("user"):
        notifications.notify(
            member.user,
            kind="meeting",
            dedupe_key=f"meeting:{meeting.pk}:{event}",
            title=title,
            body=format_lazy("{}: {}", club.name, lazy(_when, str)(meeting.starts_at)),
            url=reverse("club_detail", args=[club.pk]),
        )


@transaction.atomic
def save(club, starts_at, location_or_link="", note=""):
    """Create the club's upcoming meeting, or change the one it already has."""
    if starts_at <= timezone.now():
        raise ClubError(gettext("Toplantı zamanı ileride olmalı."))
    values = {
        "starts_at": starts_at, "location_or_link": location_or_link, "note": note,
        "club_reading": active_reading(club),
    }
    meeting = upcoming(club)
    if meeting is None:
        club.meetings.filter(status=Status.PLANNED).update(
            status=Status.DONE, updated_at=timezone.now()
        )
        meeting = Meeting.objects.create(club=club, **values)
        _tell_members(meeting, gettext_lazy("Yeni toplantı"), "new")
        return meeting
    changed = any(getattr(meeting, name) != value for name, value in values.items()
                  if name != "club_reading")
    for name, value in values.items():
        setattr(meeting, name, value)
    meeting.save()
    if changed:
        _tell_members(meeting, gettext_lazy("Toplantı güncellendi"), meeting.updated_at.timestamp())
    return meeting


@transaction.atomic
def cancel(meeting):
    meeting.status = Status.CANCELLED
    meeting.save(update_fields=["status", "updated_at"])
    _tell_members(meeting, gettext_lazy("Toplantı iptal edildi"), "cancelled")


def _member_records(club_ids, user):
    """{club id: (common book reading, the member's copy of it once started)}, in two queries."""
    readings = ClubReading.objects.filter(
        club_id__in=club_ids, status=ClubReading.Status.ACTIVE
    )
    mine = {
        item.club_reading_id: item.user_book
        for item in ReadingParticipant.objects.filter(
            club_reading__in=readings, user=user
        ).select_related("user_book__book")
    }
    return {reading.club_id: (reading, mine.get(reading.pk)) for reading in readings}


def _member_record(club, user):
    return _member_records([club.pk], user).get(club.pk, (None, None))


def _finished(record):
    total = record.total_pages
    return record.status == UserBook.Status.FINISHED or bool(
        total and record.current_page >= total
    )


def motivation(meeting, user, found=None):
    """One line a day, matching where this member is; silent for a book they put down."""
    reading, record = found or _member_record(meeting.club, user)
    if reading is None or (record and record.status == UserBook.Status.ABANDONED):
        return ""
    if record is None or record.status == UserBook.Status.WANT:
        pool = phrases.NOT_STARTED
    elif _finished(record):
        pool = phrases.FINISHED
    else:
        pool = phrases.READING
    # Changes daily, and members of one club do not all see the same line.
    return gettext(pool[(timezone.localdate().toordinal() + user.pk) % len(pool)])


def daily_target(meeting, user, found=None):
    """A short, encouraging line about this member's own progress; never a reproach."""
    reading, record = found or _member_record(meeting.club, user)
    if reading is None:
        return ""
    if record is None or record.status == UserBook.Status.WANT:
        return gettext("Ortak kitapta “Okumaya başla” dersen günlük hedefin burada görünür.")
    if record.status == UserBook.Status.ABANDONED:
        return ""
    total = record.total_pages
    if _finished(record):
        return gettext("Kitabı bitirdin, tebrikler!")
    if not total:
        return gettext("Günlük hedef için kitabının sayfa sayısını gir.")
    remaining = total - record.current_page
    days = days_left(meeting)
    if days <= 0:
        return gettext("Toplantı bugün; kalan %(remaining)s sayfa.") % {"remaining": remaining}
    per_day = -(-remaining // days)
    return gettext("Günde %(per_day)s sayfayla toplantıya yetişirsin.") % {"per_day": per_day}


def card(meeting, user, found=None):
    found = found or _member_record(meeting.club, user)
    days = days_left(meeting)
    return {
        "meeting": meeting,
        "countdown": gettext("Bugün") if days == 0 else gettext("Yarın") if days == 1
        else gettext("%(days)s gün kaldı") % {"days": days},
        "target": daily_target(meeting, user, found),
        "motivation": motivation(meeting, user, found),
    }


def cards_for(user):
    """Upcoming meetings of every club the user belongs to, soonest first."""
    meetings = list(
        _planned().filter(club__memberships__user=user).select_related("club")
        .order_by("starts_at", "pk")
    )
    records = _member_records([meeting.club_id for meeting in meetings], user)
    return [
        card(meeting, user, records.get(meeting.club_id, (None, None))) for meeting in meetings
    ]
