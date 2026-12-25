from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog import services as catalog
from apps.catalog.models import Genre
from apps.clubs.models import Club, ClubReading, Meeting, Membership
from apps.library.models import ProgressLog, UserBook

# Public sample password for local demo accounts; the command refuses to run without DEBUG.
DEMO_PASSWORD = "demo-parola-123"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
USERS = [("ayse", "Ayşe"), ("mehmet", "Mehmet"), ("zeynep", "Zeynep")]

# Page counts are approximate and differ between editions.
BOOKS = [
    ("Tutunamayanlar", "Oğuz Atay", 724, "roman"),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", 382, "roman"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", 160, "roman"),
    ("İçimizdeki Şeytan", "Sabahattin Ali", 268, "roman"),
    ("İnce Memed", "Yaşar Kemal", 436, "roman"),
    ("Benim Adım Kırmızı", "Orhan Pamuk", 472, "tarih"),
    ("Puslu Kıtalar Atlası", "İhsan Oktay Anar", 238, "fantastik"),
    ("Aylak Adam", "Yusuf Atılgan", 192, "roman"),
    ("Çalıkuşu", "Reşat Nuri Güntekin", 544, "klasik"),
    ("İstanbul Hatırası", "Ahmet Ümit", 568, "polisiye"),
    ("Suç ve Ceza", "Fyodor Dostoyevski", 687, "klasik"),
    ("Anna Karenina", "Lev Tolstoy", 1062, "klasik"),
    ("Sefiller", "Victor Hugo", 1724, "klasik"),
    ("Dönüşüm", "Franz Kafka", 74, "klasik"),
    ("Yabancı", "Albert Camus", 111, "felsefe"),
    ("1984", "George Orwell", 352, "bilim-kurgu"),
    ("Fahrenheit 451", "Ray Bradbury", 208, "bilim-kurgu"),
    ("Dune", "Frank Herbert", 712, "bilim-kurgu"),
    ("Mülksüzler", "Ursula K. Le Guin", 336, "bilim-kurgu"),
    ("Yerdeniz Büyücüsü", "Ursula K. Le Guin", 200, "fantastik"),
    ("Hobbit", "J. R. R. Tolkien", 368, "fantastik"),
    ("Yüzyıllık Yalnızlık", "Gabriel García Márquez", 464, "roman"),
    ("Körlük", "José Saramago", 336, "roman"),
    ("Simyacı", "Paulo Coelho", 188, "roman"),
    ("Küçük Prens", "Antoine de Saint-Exupéry", 96, "cocuk"),
    ("Sapiens", "Yuval Noah Harari", 412, "tarih"),
    ("İnsanın Anlam Arayışı", "Viktor E. Frankl", 165, "psikoloji"),
    ("Sofie'nin Dünyası", "Jostein Gaarder", 590, "felsefe"),
    ("Doğu Ekspresinde Cinayet", "Agatha Christie", 264, "polisiye"),
    ("Memleketimden İnsan Manzaraları", "Nâzım Hikmet", 544, "siir"),
]


class Command(BaseCommand):
    help = "Create demo users, books and a club (DEBUG only)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo yalnızca DEBUG açıkken çalışır.")
        # Demo accounts have a public password and must never reach a shared database.
        database = settings.DATABASES["default"]
        is_local = database["ENGINE"].endswith("sqlite3") or database.get("HOST") in LOCAL_HOSTS
        if not is_local:
            raise CommandError("seed_demo uzak bir veritabanında çalışmaz.")

        users = []
        for username, display_name in USERS:
            user, created = User.objects.get_or_create(
                username=username, defaults={"email": f"{username}@example.com"}
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                user.profile.display_name = display_name
                user.profile.save()
            users.append(user)

        books = []
        for title, author, pages, genre in BOOKS:
            book = catalog.find_existing(users[0], title, [author])
            if book is None or book.created_by_id:
                book = catalog.create_book(
                    title=title,
                    author_names=[author],
                    genres=Genre.objects.filter(slug=genre),
                    page_count=pages,
                    language="tr",
                )
            books.append(book)

        for offset, user in enumerate(users):
            self._fill_library(user, books[offset * 4:] + books[: offset * 4])

        owner = users[0]
        club, _ = Club.objects.get_or_create(
            name="Salı Akşamı Okurları",
            owner=owner,
            defaults={"description": "Ayda bir kitap, bir buluşma."},
        )
        for user in users:
            role = Membership.Role.OWNER if user == owner else Membership.Role.MEMBER
            Membership.objects.get_or_create(club=club, user=user, defaults={"role": role})
        today = timezone.localdate()
        ClubReading.objects.get_or_create(
            club=club,
            status=ClubReading.Status.ACTIVE,
            defaults={
                "book": books[0],
                "started_on": today,
                "target_date": today + timedelta(days=21),
            },
        )
        Meeting.objects.get_or_create(
            club=club,
            status=Meeting.Status.PLANNED,
            defaults={
                "starts_at": timezone.now() + timedelta(days=12),
                "location_or_link": "Kadıköy, sahildeki kafe",
            },
        )
        self.stdout.write(self.style.SUCCESS(
            f"Hazır: ayse, mehmet, zeynep (parola: {DEMO_PASSWORD})"
        ))

    def _fill_library(self, user, books):
        today = timezone.localdate()
        status = UserBook.Status
        plan = [status.READING] * 2 + [status.FINISHED] * 6 + [status.WANT] * 3 + [status.ABANDONED]
        for index, (book, shelf) in enumerate(zip(books, plan, strict=False)):
            defaults = {"status": shelf}
            if shelf == status.READING:
                defaults.update(
                    started_on=today - timedelta(days=10), current_page=book.page_count // 3
                )
            elif shelf == status.FINISHED:
                year, month = divmod(today.year * 12 + today.month - 1 - index, 12)
                defaults.update(
                    current_page=book.page_count,
                    finished_year=year,
                    finished_month=month + 1,
                    rating=3 + index % 3,
                )
            elif shelf == status.ABANDONED:
                defaults.update(current_page=book.page_count // 5, rating=2)
            user_book, created = UserBook.objects.get_or_create(
                user=user, book=book, defaults=defaults
            )
            if created and shelf == status.READING:
                ProgressLog.objects.create(
                    user_book=user_book,
                    logged_on=today,
                    from_page=0,
                    to_page=user_book.current_page,
                )
