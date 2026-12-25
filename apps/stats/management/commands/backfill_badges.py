from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.stats import badges


class Command(BaseCommand):
    help = "Award badges for data that existed before badges did, without notifications."

    def handle(self, *args, **options):
        total = sum(len(badges.award(user, notify=False)) for user in User.objects.iterator())
        self.stdout.write(self.style.SUCCESS(f"{total} rozet verildi."))
