from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dates import MONTHS
from django.utils.translation import gettext, gettext_lazy
from django.views.decorators.http import require_POST

from apps.assistant import services as discovery
from apps.catalog import services as catalog
from apps.catalog.forms import ManualBookForm, PickForm, SearchForm
from apps.catalog.isbn import extract_isbn
from apps.catalog.models import Book, Genre
from apps.clubs import meetings
from apps.clubs import services as clubs
from config.images import ImageError, reencode

from . import forms, services
from .models import UserBook

INVALID_INPUT = gettext_lazy("Girdiğin değer geçersiz.")
COVER_SIZE = 800


def _own_book(request, pk):
    """Someone else's record is indistinguishable from a missing one (404)."""
    queryset = UserBook.objects.select_related("book").prefetch_related("book__authors")
    return get_object_or_404(queryset, pk=pk, user=request.user)


def home(request):
    return render(
        request,
        "library/home.html",
        {
            "reading": services.shelf(request.user, UserBook.Status.READING),
            "club_readings": clubs.readings_for(request.user),
            "meeting_cards": meetings.cards_for(request.user),
            "most_added": discovery.most_added()[:3],
        },
    )


def library(request):
    status = request.GET.get("tab")
    if status not in UserBook.Status.values:
        status = UserBook.Status.READING
    query = request.GET.get("q", "").strip()[:100]
    genre = request.GET.get("genre", "")
    sort = request.GET.get("sort", "added")
    counts = services.shelf_counts(request.user)
    return render(
        request,
        "library/library.html",
        {
            "tabs": [(value, label, counts[value]) for value, label in UserBook.Status.choices],
            "status": status,
            "books": services.shelf(request.user, status, query, genre, sort),
            "query": query,
            "genre": genre,
            "sort": sort,
            "genres": Genre.objects.all(),
            "sorts": services.SORTS.items(),
        },
    )


def _added(request, user_book, created):
    if created:
        messages.success(request, gettext("Kitap kütüphanene eklendi."))
        if user_book.status == UserBook.Status.FINISHED:
            messages.info(
                request,
                gettext(
                    "Ne zaman okuduğunu aşağıdan girebilirsin; "
                    "girene kadar yıllık istatistiğe eklenmez."
                ),
            )
    else:
        messages.info(request, gettext("Bu kitap zaten kütüphanende. Mevcut kaydın açıldı."))
    return redirect("book_detail", pk=user_book.pk)


def add_book(request):
    isbn = request.GET.get("isbn", "")[:20]
    form = ManualBookForm(
        request.POST or None,
        request.FILES or None,
        status_choices=UserBook.Status.choices,
        initial={"status": UserBook.Status.WANT, "isbn": isbn},
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            cover = reencode(data["cover"], COVER_SIZE) if data["cover"] else None
        except ImageError as error:
            form.add_error("cover", str(error))
        else:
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
                cover=cover,
            )
            return _added(request, user_book, created)
    return render(
        request,
        "catalog/add.html",
        {
            "form": form,
            "search_form": SearchForm(),
            "tab": "manual"
            if request.method == "POST" or isbn
            else "scan"
            if request.GET.get("tab") == "scan"
            else "search",
        },
    )


@require_POST
def scan_code(request):
    isbn = extract_isbn(request.POST.get("code", "")[:500])
    if not isbn:
        messages.info(request, gettext("Bu kodda kitap bilgisi yok."))
        return redirect(f"{reverse('add_book')}?tab=scan")
    return redirect(f"{reverse('search_books')}?q={isbn}")


def search(request):
    form = SearchForm(request.GET or None)
    context = {"search_form": form, "statuses": UserBook.Status.choices, "results": None}
    if form.is_valid():
        query = form.cleaned_data["q"].strip()
        try:
            language = form.cleaned_data["lang"]
            context["results"] = catalog.search_books(request.user, query, language)
        except catalog.SearchLimit as error:
            context["limit_error"] = str(error)
    elif form.is_bound:
        context["limit_error"] = gettext("Aramak için en az 2 karakter yaz.")
    partial = request.headers.get("HX-Request")
    return render(request, "catalog/_results.html" if partial else "catalog/search.html", context)


@require_POST
def pick_book(request):
    form = PickForm(request.POST, status_choices=UserBook.Status.choices)
    if not form.is_valid():
        messages.error(request, INVALID_INPUT)
        return redirect("add_book")
    source, source_id = form.cleaned_data["source"], form.cleaned_data["source_id"]
    status = form.cleaned_data["status"]
    if source == "local":
        if not source_id.isdecimal():
            raise Http404
        book = get_object_or_404(Book.objects.visible_to(request.user), pk=source_id)
        shelved = services.find_shelved(
            request.user, book.title, [a.name for a in book.authors.all()], book.isbn13
        )
        if shelved:
            return _added(request, shelved, False)
        return _added(request, *services.shelve(request.user, book, status))
    data = catalog.cached_result(source, source_id)
    if data is None:
        messages.error(request, gettext("Arama sonucunun süresi doldu. Lütfen tekrar ara."))
        return redirect("add_book")
    return _added(request, *services.add_external(request.user, data, status))


def remove_book(request, pk):
    user_book = _own_book(request, pk)
    if request.method == "POST":
        title = user_book.book.title
        services.remove_book(user_book)
        messages.success(
            request, gettext("“%(title)s” kütüphanenden kaldırıldı.") % {"title": title}
        )
        return redirect("library")
    return render(request, "library/remove.html", {"item": user_book})


def _progress_context(user_book, error="", reached_end=False):
    return {"item": user_book, "progress_error": error, "reached_end": reached_end}


def book_detail(request, pk):
    user_book = _own_book(request, pk)
    return render(
        request,
        "library/detail.html",
        {
            **_progress_context(user_book, reached_end=request.GET.get("bitti") == "1"),
            "statuses": UserBook.Status.choices,
            "visibilities": UserBook.Visibility.choices,
            "months": list(MONTHS.items()),
            "stars": range(1, 6),
            "reviews": services.public_reviews(user_book),
        },
    )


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
        messages.success(
            request,
            gettext("Raf güncellendi: %(shelf)s.") % {"shelf": user_book.get_status_display()},
        )
    except services.LibraryError as exc:
        messages.error(request, str(exc))
    return redirect("book_detail", pk=pk)


@require_POST
def update_page_count(request, pk):
    return _update(
        request,
        pk,
        forms.PageCountForm,
        lambda item, data: services.set_page_count(item, data["page_count"]),
        gettext("Sayfa sayısı kaydedildi."),
    )


@require_POST
def update_rating(request, pk):
    return _update(
        request,
        pk,
        forms.RatingForm,
        lambda item, data: services.set_rating(item, data["rating"]),
        gettext("Puanın kaydedildi."),
    )


@require_POST
def update_review(request, pk):
    return _update(
        request,
        pk,
        forms.ReviewForm,
        lambda item, data: services.set_review(item, data["review"], data["review_visibility"]),
        gettext("Yorumun kaydedildi."),
    )


@require_POST
def update_finished_date(request, pk):
    return _update(
        request,
        pk,
        forms.FinishedDateForm,
        lambda item, data: services.set_finished_date(
            item, data["finished_year"], data["finished_month"]
        ),
        gettext("Okuma tarihi kaydedildi."),
    )
