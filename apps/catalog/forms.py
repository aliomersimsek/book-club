from django import forms
from django.utils.translation import gettext, gettext_lazy

from config.images import PhotoField

from .isbn import to_isbn13
from .models import Genre
from .services import split_authors


class ManualBookForm(forms.Form):
    title = forms.CharField(label=gettext_lazy("Kitap adı"), max_length=300)
    authors = forms.CharField(
        label=gettext_lazy("Yazar"),
        max_length=500,
        help_text=gettext_lazy("Birden fazla yazarı virgülle ayır."),
    )
    isbn = forms.CharField(label="ISBN", max_length=20, required=False)
    page_count = forms.IntegerField(
        label=gettext_lazy("Sayfa sayısı"), min_value=1, max_value=20000, required=False
    )
    genres = forms.ModelMultipleChoiceField(
        label=gettext_lazy("Tür"),
        queryset=Genre.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    publisher = forms.CharField(label=gettext_lazy("Yayınevi"), max_length=200, required=False)
    published_year = forms.IntegerField(
        label=gettext_lazy("Basım yılı"), min_value=1, max_value=2100, required=False
    )
    language = forms.ChoiceField(
        label=gettext_lazy("Dil"),
        required=False,
        choices=[
            ("", gettext_lazy("Belirtilmedi")),
            ("tr", gettext_lazy("Türkçe")),
            ("en", gettext_lazy("İngilizce")),
            ("other", gettext_lazy("Diğer")),
        ],
    )
    description = forms.CharField(
        label=gettext_lazy("Açıklama"), required=False, widget=forms.Textarea(attrs={"rows": 3})
    )
    cover = PhotoField(label=gettext_lazy("Kapak fotoğrafı"), required=False)
    status = forms.ChoiceField(label=gettext_lazy("Raf"))

    def __init__(self, *args, status_choices, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = status_choices

    def clean_authors(self):
        names = split_authors(self.cleaned_data["authors"])
        if not names:
            raise forms.ValidationError(gettext("En az bir yazar gir."))
        if any(len(name) > 200 for name in names):
            raise forms.ValidationError(gettext("Yazar adı çok uzun."))
        return names

    def clean(self):
        data = super().clean()
        raw = data.get("isbn")
        data["isbn13"], data["isbn10"] = None, ""
        if raw:
            try:
                data["isbn13"], data["isbn10"] = to_isbn13(raw)
            except ValueError as error:
                self.add_error("isbn", str(error))
        return data


class SearchForm(forms.Form):
    q = forms.CharField(label=gettext_lazy("Ad, yazar veya ISBN"), min_length=2, max_length=120)
    lang = forms.ChoiceField(
        label=gettext_lazy("Dil"),
        required=False,
        choices=[
            ("", gettext_lazy("Tümü")),
            ("tr", gettext_lazy("Türkçe")),
            ("en", gettext_lazy("İngilizce")),
        ],
    )


class PickForm(forms.Form):
    source = forms.ChoiceField(
        choices=[("local", "local"), ("google", "google"), ("openlibrary", "openlibrary")]
    )
    source_id = forms.CharField(max_length=100)
    status = forms.ChoiceField()

    def __init__(self, *args, status_choices, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = status_choices
