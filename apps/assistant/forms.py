from django import forms
from django.utils.translation import gettext_lazy

from apps.catalog.models import Genre


class FilterForm(forms.Form):
    genre = forms.ModelChoiceField(
        label=gettext_lazy("Tür"),
        queryset=Genre.objects.all(),
        to_field_name="slug",
        required=False,
        empty_label=gettext_lazy("Tümü"),
    )
    language = forms.ChoiceField(
        label=gettext_lazy("Dil"),
        required=False,
        choices=[
            ("", gettext_lazy("Tümü")),
            ("tr", gettext_lazy("Türkçe")),
            ("en", gettext_lazy("İngilizce")),
        ],
    )
    author = forms.CharField(label=gettext_lazy("Yazar"), required=False, max_length=120)
    year_from = forms.IntegerField(
        label=gettext_lazy("Yıl (en az)"), required=False, min_value=1, max_value=2100
    )
    year_to = forms.IntegerField(
        label=gettext_lazy("Yıl (en çok)"), required=False, min_value=1, max_value=2100
    )
    max_pages = forms.IntegerField(
        label=gettext_lazy("Sayfa (en çok)"), required=False, min_value=1
    )
