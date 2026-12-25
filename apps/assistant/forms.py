from django import forms

from apps.catalog.models import Genre


class FilterForm(forms.Form):
    genre = forms.ModelChoiceField(
        label="Tür", queryset=Genre.objects.all(), to_field_name="slug",
        required=False, empty_label="Tümü",
    )
    language = forms.ChoiceField(
        label="Dil", required=False,
        choices=[("", "Tümü"), ("tr", "Türkçe"), ("en", "İngilizce")],
    )
    author = forms.CharField(label="Yazar", required=False, max_length=120)
    year_from = forms.IntegerField(
        label="Yıl (en az)", required=False, min_value=1, max_value=2100
    )
    year_to = forms.IntegerField(label="Yıl (en çok)", required=False, min_value=1, max_value=2100)
    max_pages = forms.IntegerField(label="Sayfa (en çok)", required=False, min_value=1)
