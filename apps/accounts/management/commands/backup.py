import os
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Write the database to backups/ as JSON. Restore with loaddata after migrate."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=str(Path(settings.BASE_DIR) / "backups"))

    def handle(self, *args, **options):
        folder = Path(options["dir"])
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"backup-{timezone.localtime():%Y%m%d-%H%M%S}.json"
        # The file holds e-mail addresses and password hashes: readable by its owner only.
        os.close(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600))
        call_command(
            "dumpdata",
            natural_foreign=True,
            exclude=["contenttypes", "auth.permission", "sessions"],
            output=str(path),
            verbosity=0,
        )
        self.stdout.write(f"Yedek yazıldı: {path}")
