from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from django.views.decorators.http import require_POST

from apps.accounts.models import User

from . import forms, meetings, services
from .models import Club, Suggestion


def _club(request, pk):
    """Non-members cannot tell a club exists (404)."""
    return get_object_or_404(Club, pk=pk, memberships__user=request.user)


def _owned(request, pk):
    club = _club(request, pk)
    if club.owner_id != request.user.pk:
        raise PermissionDenied
    return club


def _back(club):
    return redirect("club_detail", pk=club.pk)


def _attempt(request, action, success):
    try:
        action()
    except services.ClubError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, success)


def index(request):
    form = forms.ClubForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        club = services.create_club(request.user, **form.cleaned_data)
        messages.success(request, gettext("Kulüp kuruldu."))
        return _back(club)
    clubs = list(Club.objects.filter(memberships__user=request.user).order_by("name", "pk"))
    readings = {reading.club_id: reading for reading in services.readings_for(request.user)}
    for club in clubs:
        club.reading = readings.get(club.pk)
    invitations = (
        services.open_invitations()
        .filter(invited_user=request.user)
        .select_related("club", "invited_by__profile")
    )
    return render(
        request,
        "clubs/index.html",
        {
            "clubs": clubs,
            "invitations": [(item, services.display_name(item.invited_by)) for item in invitations],
            "form": form,
        },
    )


@require_POST
def answer_invitation(request, pk):
    invitation = get_object_or_404(services.open_invitations(), pk=pk, invited_user=request.user)
    if request.POST.get("answer") == "accept":
        messages.success(request, gettext("Kulübe katıldın."))
        return _back(services.join(invitation, request.user))
    services.decline(invitation)
    messages.info(request, gettext("Daveti reddettin."))
    return redirect("clubs")


def join_link(request, token):
    invitation = (
        services.open_invitations()
        .filter(token=token, invited_user__isnull=True)
        .select_related("club")
        .first()
    )
    if invitation is None:
        return render(request, "clubs/invite.html", {"invitation": None}, status=404)
    if invitation.club.memberships.filter(user=request.user).exists():
        return _back(invitation.club)
    if request.method == "POST":
        messages.success(request, gettext("Kulübe katıldın."))
        return _back(services.join(invitation, request.user))
    return render(request, "clubs/invite.html", {"invitation": invitation})


def detail(request, pk):
    club = _club(request, pk)
    is_owner = club.owner_id == request.user.pk
    reading = services.active_reading(club)
    context = {
        "club": club,
        "is_owner": is_owner,
        "reading": reading,
        "members": [
            (member, services.display_name(member.user))
            for member in club.memberships.select_related("user__profile").order_by(
                "created_at", "pk"
            )
        ],
        "suggestions": services.suggestions(club, request.user),
        "suggest_form": forms.SuggestForm(user=request.user, auto_id="suggest_%s"),
        "scores": range(1, 6),
    }
    if reading:
        context["board"] = services.progress_board(club, reading)
        context["joined"] = reading.participants.filter(
            user=request.user, user_book__isnull=False
        ).first()
    meeting = meetings.upcoming(club)
    if meeting:
        context["meeting_card"] = meetings.card(meeting, request.user)
    if is_owner:
        context["meeting_form"] = forms.MeetingForm(
            auto_id="meeting_%s",
            initial={
                "starts_at": timezone.localtime(meeting.starts_at),
                "location_or_link": meeting.location_or_link,
                "note": meeting.note,
            }
            if meeting
            else None,
        )
        context["book_form"] = forms.SetBookForm(user=request.user, auto_id="set_%s")
        context["invite_form"] = forms.InviteForm()
        context["invitations"] = [
            (
                item,
                request.build_absolute_uri(reverse("join_link", args=[item.token])),
            )
            for item in services.open_invitations()
            .filter(club=club)
            .select_related("invited_user")
            .order_by("created_at", "pk")
        ]
    return render(request, "clubs/detail.html", context)


@require_POST
def start_reading(request, pk):
    club = _club(request, pk)
    reading = services.active_reading(club)
    if reading is None:
        return _back(club)
    user_book = services.start_reading(reading, request.user)
    messages.success(request, gettext("Kitap kütüphanene bağlandı. Sayfanı buradan girebilirsin."))
    return redirect("book_detail", pk=user_book.pk)


@require_POST
def set_book(request, pk):
    club = _owned(request, pk)
    form = forms.SetBookForm(request.POST, user=request.user)
    if form.is_valid():
        services.set_book(club, form.cleaned_data["book"], form.cleaned_data["target_date"])
        messages.success(request, gettext("Ortak kitap kaydedildi."))
    else:
        messages.error(request, gettext("Kütüphanenden bir kitap ve geçerli bir tarih seç."))
    return _back(club)


@require_POST
def save_meeting(request, pk):
    club = _owned(request, pk)
    form = forms.MeetingForm(request.POST)
    if form.is_valid():
        _attempt(
            request,
            lambda: meetings.save(club, **form.cleaned_data),
            gettext("Toplantı kaydedildi."),
        )
    else:
        messages.error(request, gettext("Geçerli bir tarih ve saat gir."))
    return _back(club)


def cancel_meeting(request, pk):
    club = _owned(request, pk)
    meeting = meetings.upcoming(club)
    if meeting is None:
        return _back(club)
    if request.method == "POST":
        meetings.cancel(meeting)
        messages.success(request, gettext("Toplantı iptal edildi."))
        return _back(club)
    return render(
        request,
        "clubs/confirm.html",
        {
            "club": club,
            "title": gettext("Toplantıyı iptal et"),
            "text": gettext("Üyelere iptal bildirimi gider."),
            "button": gettext("İptal et"),
        },
    )


@require_POST
def add_suggestion(request, pk):
    club = _club(request, pk)
    form = forms.SuggestForm(request.POST, user=request.user)
    if form.is_valid():
        data = form.cleaned_data
        _attempt(
            request,
            lambda: services.suggest(club, request.user, data["book"], data["note"]),
            gettext("Önerin eklendi."),
        )
    else:
        messages.error(request, gettext("Kütüphanenden bir kitap seç."))
    return _back(club)


def _suggestion(club, pk):
    return get_object_or_404(Suggestion, pk=pk, club=club)


@require_POST
def rate_suggestion(request, pk, suggestion_pk):
    club = _club(request, pk)
    suggestion = _suggestion(club, suggestion_pk)
    value = request.POST.get("score", "")
    score = int(value) if value in {"1", "2", "3", "4", "5"} else 0
    _attempt(
        request,
        lambda: services.rate(suggestion, request.user, score),
        gettext("Puanın kaydedildi."),
    )
    return _back(club)


@require_POST
def select_suggestion(request, pk, suggestion_pk):
    club = _owned(request, pk)
    suggestion = get_object_or_404(
        Suggestion, pk=suggestion_pk, club=club, status=Suggestion.Status.OPEN
    )
    services.set_book(club, suggestion.book)
    messages.success(request, gettext("Öneri ortak kitap oldu."))
    return _back(club)


@require_POST
def archive_suggestion(request, pk, suggestion_pk):
    club = _club(request, pk)
    suggestion = _suggestion(club, suggestion_pk)
    if request.user.pk not in (club.owner_id, suggestion.suggested_by_id):
        raise PermissionDenied
    services.archive(suggestion)
    messages.success(request, gettext("Öneri kaldırıldı."))
    return _back(club)


@require_POST
def invite(request, pk):
    club = _owned(request, pk)
    form = forms.InviteForm(request.POST)
    if form.is_valid():
        _attempt(
            request,
            lambda: services.invite_user(club, request.user, form.cleaned_data["username"]),
            gettext("Davet gönderildi."),
        )
    return _back(club)


@require_POST
def create_link(request, pk):
    club = _owned(request, pk)
    services.create_link(club, request.user)
    messages.success(request, gettext("Davet bağlantısı oluşturuldu."))
    return _back(club)


@require_POST
def cancel_invitation(request, pk, invitation_pk):
    club = _owned(request, pk)
    invitation = get_object_or_404(services.open_invitations(), pk=invitation_pk, club=club)
    services.cancel_invitation(invitation)
    messages.success(request, gettext("Davet iptal edildi."))
    return _back(club)


def _member(club, user_pk):
    return get_object_or_404(User, pk=user_pk, memberships__club=club)


@require_POST
def remove_member(request, pk, user_pk):
    club = _owned(request, pk)
    member = _member(club, user_pk)
    _attempt(request, lambda: services.remove_member(club, member), gettext("Üye çıkarıldı."))
    return _back(club)


def transfer(request, pk, user_pk):
    club = _owned(request, pk)
    member = _member(club, user_pk)
    if request.method == "POST":
        _attempt(
            request,
            lambda: services.transfer_ownership(club, member),
            gettext("Yöneticilik devredildi."),
        )
        return _back(club)
    return render(
        request,
        "clubs/confirm.html",
        {
            "club": club,
            "title": gettext("Yöneticiliği devret"),
            "text": gettext("%(name)s kulübün yöneticisi olacak; sen üye kalacaksın.")
            % {"name": services.display_name(member)},
            "button": gettext("Devret"),
        },
    )


def leave(request, pk):
    club = _club(request, pk)
    if request.method == "POST":
        try:
            services.leave(club, request.user)
        except services.ClubError as error:
            messages.error(request, str(error))
            return _back(club)
        messages.success(request, gettext("“%(club)s” kulübünden ayrıldın.") % {"club": club.name})
        return redirect("clubs")
    return render(
        request,
        "clubs/confirm.html",
        {
            "club": club,
            "title": gettext("Kulüpten ayrıl"),
            "text": gettext(
                "Verdiğin puanlar ve panodaki ilerlemen silinir. Kütüphanendeki kitaplar kalır."
            ),
            "button": gettext("Ayrıl"),
        },
    )


def delete(request, pk):
    club = _owned(request, pk)
    if request.method == "POST":
        name = club.name
        services.delete_club(club)
        messages.success(request, gettext("“%(club)s” kulübü silindi.") % {"club": name})
        return redirect("clubs")
    return render(
        request,
        "clubs/confirm.html",
        {
            "club": club,
            "title": gettext("Kulübü sil"),
            "text": gettext(
                "Kulüp, üyelikler, öneriler ve puanlar kalıcı olarak silinir. "
                "Üyelerin kütüphaneleri değişmez."
            ),
            "button": gettext("Kalıcı olarak sil"),
        },
    )
