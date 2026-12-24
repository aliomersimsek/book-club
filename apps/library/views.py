from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.assistant.sample_data import POPULAR, RECOMMENDATIONS
from apps.catalog.forms import ManualBookForm
from apps.catalog.models import Genre
from apps.clubs.sample_data import MEETING

from . import forms, services
from .models import UserBook

MONTHS = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
INVALID_INPUT = "Girdiğin değer geçersiz."


def _own_book(request, pk):
    """Someone else's record is indistinguishable from a missing one (404)."""
    queryset = UserBook.objects.select_related("book").prefetch_related("book__authors")
    return get_object_or_404(queryset, pk=pk, user=request.user)


def home(request):
    return render(request, "library/home.html", {
        "reading": services.shelf(request.user, UserBook.Status.READING),
        "meeting": MEETING,
        "recommendations": RECOMMENDATIONS[:2],
        "popular": POPULAR[:3],
    })


def library(request):
    status = request.GET.get("tab")
    if status not in UserBook.Status.values:
        status = UserBook.Status.READING
    query = request.GET.get("q", "").strip()[:100]
    genre = request.GET.get("genre", "")
    sort = request.GET.get("sort", "added")
    counts = services.shelf_counts(request.user)
    return render(request, "library/library.html", {
        "tabs": [(value, label, counts[value]) for value, label in UserBook.Status.choices],
        "status": status,
        "books": services.shelf(request.user, status, query, genre, sort),
        "query": query,
        "genre": genre,
        "sort": sort,
        "genres": Genre.objects.all(),
        "sorts": services.SORTS.items(),
    })


def add_book(request):
    form = ManualBookForm(
        request.POST or None,
        status_choices=UserBook.Status.choices,
        initial={"status": UserBook.Status.WANT},
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user_book, created = services.add_book(
            request.user,
            status=data["status"],
            title=data["title"],
            author_names=data["authors"],
            isbn13=data["isbn13"],
            isbn10=data["isbn10"],
            genres=data["genres"],
            page_count=data["page_count"],
            publisher=data["publisher"],
            published_year=data["published_year"],
            language=data["language"],
            description=data["description"],
        )
        if created:
            messages.success(request, "Kitap kütüphanene eklendi.")
        else:
            messages.info(request, "Bu kitap zaten kütüphanende. Mevcut kaydın açıldı.")
        return redirect("book_detail", pk=user_book.pk)
    return render(request, "catalog/add.html", {"form": form})


def _progress_context(user_book, error="", reached_end=False):
    return {"item": user_book, "progress_error": error, "reached_end": reached_end}


def book_detail(request, pk):
    user_book = _own_book(request, pk)
    return render(request, "library/detail.html", {
        **_progress_context(user_book, reached_end=request.GET.get("bitti") == "1"),
        "statuses": UserBook.Status.choices,
        "visibilities": UserBook.Visibility.choices,
        "months": list(enumerate(MONTHS, start=1)),
        "stars": range(1, 6),
    })


@require_POST
def update_progress(request, pk):
    user_book = _own_book(request, pk)
    form = forms.PageForm(request.POST)
    error, reached_end = "", False
    if form.is_valid():
        try:
            reached_end = services.set_page(user_book, form.cleaned_data["page"])
        except services.LibraryError as exc:
            error = str(exc)
    else:
        error = form.errors["page"][0]
    if request.headers.get("HX-Request"):
        user_book.refresh_from_db(fields=["current_page"])
        context = _progress_context(user_book, error, reached_end)
        return render(request, "library/_progress.html", context)
    if error:
        messages.error(request, error)
    url = redirect("book_detail", pk=pk)
    if reached_end:
        url["Location"] += "?bitti=1"
    return url


def _update(request, pk, form_class, apply, success):
    """Shared handling for the small forms on the book page."""
    user_book = _own_book(request, pk)
    form = form_class(request.POST)
    if not form.is_valid():
        messages.error(request, INVALID_INPUT)
    else:
        try:
            apply(user_book, form.cleaned_data)
            messages.success(request, success)
        except services.LibraryError as exc:
            messages.error(request, str(exc))
    return redirect("book_detail", pk=pk)


@require_POST
def update_status(request, pk):
    user_book = _own_book(request, pk)
    try:
        services.change_status(user_book, request.POST.get("status", ""))
        messages.success(request, f"Raf güncellendi: {user_book.get_status_display()}.")
    except services.LibraryError as exc:
        messages.error(request, str(exc))
    return redirect("book_detail", pk=pk)


@require_POST
def update_page_count(request, pk):
    return _update(
        request, pk, forms.PageCountForm,
        lambda item, data: services.set_page_count(item, data["page_count"]),
        "Sayfa sayısı kaydedildi.",
    )


@require_POST
def update_rating(request, pk):
    return _update(
        request, pk, forms.RatingForm,
        lambda item, data: services.set_rating(item, data["rating"]),
        "Puanın kaydedildi.",
    )


@require_POST
def update_review(request, pk):
    return _update(
        request, pk, forms.ReviewForm,
        lambda item, data: services.set_review(item, data["review"], data["review_visibility"]),
        "Yorumun kaydedildi.",
    )


@require_POST
def update_finished_date(request, pk):
    return _update(
        request, pk, forms.FinishedDateForm,
        lambda item, data: services.set_finished_date(
            item, data["finished_year"], data["finished_month"]
        ),
        "Okuma tarihi kaydedildi.",
    )
