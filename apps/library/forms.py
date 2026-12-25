from django import forms
from django.utils.translation import gettext_lazy

from .models import UserBook


class PageForm(forms.Form):
    page = forms.IntegerField(
        min_value=0,
        max_value=100000,
        error_messages={
            "required": gettext_lazy("Sayfa numarasını yaz."),
            "invalid": gettext_lazy("Sayfa numarası tam sayı olmalı."),
        },
    )


class PageCountForm(forms.Form):
    page_count = forms.IntegerField(min_value=1, max_value=20000, required=False)


class RatingForm(forms.Form):
    rating = forms.IntegerField(min_value=1, max_value=5, required=False)


class ReviewForm(forms.Form):
    review = forms.CharField(required=False, max_length=5000)
    review_visibility = forms.ChoiceField(choices=UserBook.Visibility.choices)


class FinishedDateForm(forms.Form):
    finished_year = forms.IntegerField(required=False)
    finished_month = forms.IntegerField(required=False, min_value=1, max_value=12)
