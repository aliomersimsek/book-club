"""Badge definitions and awarding (project plan section 6.8)."""

from dataclasses import dataclass

from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy

from apps.accounts.models import Profile
from apps.clubs.models import Club, ReadingParticipant
from apps.library.models import UserBook
from apps.notifications import services as notifications

from . import services
from .models import UserBadge


@dataclass(frozen=True)
class Badge:
    code: str
    name: str
    condition: str
    measure: str
    target: int


BADGES = [
    Badge("first_book", gettext_lazy("İlk Sayfa"), gettext_lazy("1 kitap bitir"), "books", 1),
    Badge("books_10", gettext_lazy("Kitap Kurdu I"), gettext_lazy("10 kitap bitir"), "books", 10),
    Badge("books_50", gettext_lazy("Kitap Kurdu II"), gettext_lazy("50 kitap bitir"), "books", 50),
    Badge(
        "books_100", gettext_lazy("Kitap Kurdu III"), gettext_lazy("100 kitap bitir"), "books", 100
    ),
    Badge(
        "pages_1000",
        gettext_lazy("Sayfa Avcısı I"),
        gettext_lazy("Toplam 1.000 sayfa"),
        "pages",
        1000,
    ),
    Badge(
        "pages_10000",
        gettext_lazy("Sayfa Avcısı II"),
        gettext_lazy("Toplam 10.000 sayfa"),
        "pages",
        10000,
    ),
    Badge(
        "streak_7",
        gettext_lazy("Seri Okur I"),
        gettext_lazy("7 gün üst üste ilerleme gir"),
        "streak",
        7,
    ),
    Badge(
        "streak_30",
        gettext_lazy("Seri Okur II"),
        gettext_lazy("30 gün üst üste ilerleme gir"),
        "streak",
        30,
    ),
    Badge(
        "genres_5", gettext_lazy("Kaşif"), gettext_lazy("5 farklı türde kitap bitir"), "genres", 5
    ),
    Badge(
        "long_book", gettext_lazy("Maratoncu"), gettext_lazy("500+ sayfalık kitap bitir"), "long", 1
    ),
    Badge(
        "reviews_10", gettext_lazy("Eleştirmen"), gettext_lazy("10 kitaba yorum yaz"), "reviews", 10
    ),
    Badge(
        "goal_reached", gettext_lazy("Hedef Tamam"), gettext_lazy("Yıllık hedefe ulaş"), "goal", 1
    ),
    Badge(
        "club_founder",
        gettext_lazy("Kurucu"),
        gettext_lazy("Kulüp kur ve en az 1 üye katılsın"),
        "founder",
        1,
    ),
    Badge(
        "club_finisher",
        gettext_lazy("Takım Oyuncusu"),
        gettext_lazy("3 kulüp kitabını bitir"),
        "club_books",
        3,
    ),
]


def measures(user):
    finished = list(services.finished_books(user))
    pages = [item.total_pages or 0 for item in finished]
    genres = {
        genre.slug for item in finished for genre in item.book.genres.all() if genre.slug != "diger"
    }
    goal = Profile.objects.filter(user=user).values_list("yearly_goal", flat=True).first()
    this_year = timezone.localdate().year
    read_this_year = sum(1 for item in finished if item.finished_year == this_year)
    return {
        "books": len(finished),
        "pages": sum(pages),
        "streak": services.longest_streak(services.reading_days(user)),
        "genres": len(genres),
        "long": int(any(count >= 500 for count in pages)),
        "reviews": UserBook.objects.filter(user=user).exclude(review="").count(),
        "goal": int(bool(goal) and read_this_year >= goal),
        "founder": int(
            Club.objects.filter(owner=user)
            .annotate(size=Count("memberships"))
            .filter(size__gte=2)
            .exists()
        ),
        "club_books": ReadingParticipant.objects.filter(
            user=user, user_book__status=UserBook.Status.FINISHED
        ).count(),
    }


def award(user, notify=True):
    """Give every badge the user now qualifies for and does not have yet."""
    earned = set(UserBadge.objects.filter(user=user).values_list("badge_code", flat=True))
    missing = [badge for badge in BADGES if badge.code not in earned]
    if not missing:
        return []
    values, given = measures(user), []
    for badge in missing:
        if values[badge.measure] < badge.target:
            continue
        _, created = UserBadge.objects.get_or_create(
            user=user, badge_code=badge.code, defaults={"earned_at": timezone.now()}
        )
        if not created:
            continue
        given.append(badge.code)
        if notify:
            notifications.notify(
                user,
                kind="badge",
                dedupe_key=f"badge:{badge.code}",
                title=gettext_lazy("Yeni rozet"),
                body=format_lazy(gettext_lazy("“{badge}” rozetini kazandın."), badge=badge.name),
                url=reverse("profile"),
            )
    return given


def overview(user):
    """Every badge with whether it is earned and how far along the user is."""
    earned = set(UserBadge.objects.filter(user=user).values_list("badge_code", flat=True))
    values = measures(user)
    return [
        {
            "name": badge.name,
            "condition": badge.condition,
            "earned": badge.code in earned,
            "progress": f"{min(values[badge.measure], badge.target)} / {badge.target}",
        }
        for badge in BADGES
    ]
