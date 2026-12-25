from django import forms
from django.utils.translation import gettext_lazy

from apps.catalog.models import Book
from apps.library.models import UserBook


class ClubForm(forms.Form):
    name = forms.CharField(label=gettext_lazy("Kulüp adı"), max_length=120)
    description = forms.CharField(
        label=gettext_lazy("Açıklama"),
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class InviteForm(forms.Form):
    username = forms.CharField(label=gettext_lazy("Kullanıcı adı"), max_length=150)


class BookChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, book):
        return f"{book.title} · {book.author_names}"


class _OwnBookForm(forms.Form):
    """Only books from the user's own library that they are allowed to show others."""

    book = BookChoiceField(
        label=gettext_lazy("Kitap"),
        queryset=Book.objects.none(),
        empty_label=gettext_lazy("Kütüphanenden seç"),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Another member's manual entry stays inside the club it was shared in.
        shelved = UserBook.objects.filter(user=user).values("book_id")
        self.fields["book"].queryset = (
            Book.objects.visible_to(user)
            .filter(pk__in=shelved)
            .prefetch_related("authors")
            .order_by("title_key", "pk")
        )


class MeetingForm(forms.Form):
    starts_at = forms.DateTimeField(
        label=gettext_lazy("Tarih ve saat"),
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
    )
    location_or_link = forms.CharField(
        label=gettext_lazy("Yer veya bağlantı"), required=False, max_length=300
    )
    note = forms.CharField(label=gettext_lazy("Not (isteğe bağlı)"), required=False, max_length=500)


class SetBookForm(_OwnBookForm):
    target_date = forms.DateField(
        label=gettext_lazy("Hedef tarih (isteğe bağlı)"),
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )


class SuggestForm(_OwnBookForm):
    note = forms.CharField(label=gettext_lazy("Not (isteğe bağlı)"), required=False, max_length=500)
