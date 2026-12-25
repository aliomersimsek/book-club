"""Verify that the anonymous Supabase key cannot read the tables. Prints no secrets."""

import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

TABLES = ["accounts_user", "accounts_profile", "library_userbook", "django_session"]


def main():
    values = dotenv_values(Path(__file__).resolve().parent.parent / ".env.local")
    key = values.get("SUPABASE_ANON_KEY")
    user = urlsplit(values.get("DATABASE_URL") or "").username or ""
    ref = user.partition(".")[2]
    if not key or not ref:
        sys.exit("SUPABASE_ANON_KEY and DATABASE_URL must be set in .env.local")
    headers = {"apikey": key}
    if key.startswith("eyJ"):  # Legacy JWT keys also go in the Authorization header.
        headers["Authorization"] = f"Bearer {key}"

    readable = []
    for table in TABLES:
        url = f"https://{ref}.supabase.co/rest/v1/{table}?limit=1"
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=15) as response:
                status = response.status
                # With row level security and no policy the API answers 200 with no rows.
                if response.read().strip() != b"[]":
                    readable.append(table)
        except urllib.error.HTTPError as error:
            status = error.code
        print(f"{table}: HTTP {status}")
    if readable:
        sys.exit(f"READABLE with the anon key: {', '.join(readable)}")
    print("No table returned data. Check above that the key itself was accepted as a request.")


if __name__ == "__main__":
    main()
