from django.db import migrations

from apps.catalog.genres import GENRES


def create_genres(apps, schema_editor):
    Genre = apps.get_model("catalog", "Genre")
    for slug, name in GENRES:
        Genre.objects.get_or_create(slug=slug, defaults={"name_tr": name})


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunPython(create_genres, migrations.RunPython.noop)]
