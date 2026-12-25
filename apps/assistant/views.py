from django.shortcuts import render

from apps.catalog import services as catalog
from apps.library.models import UserBook

from . import services
from .forms import FilterForm

MODES = {"read": "Okuduklarıma göre", "library": "Kütüphaneme göre"}


def index(request):
    filtering = "ara" in request.GET
    form = FilterForm(request.GET if filtering else None)
    mode = request.GET.get("mode", "")
    chosen = request.GET.getlist("tur")[:3]
    items = services.library_of(request.user)
    context = {
        "form": form,
        "statuses": UserBook.Status.choices,
        "modes": MODES,
        "mode": mode if mode in MODES else "",
        "needs_genres": len(items) < services.MIN_BOOKS,
        "genre_choices": [
            (slug, label) for slug, label in form.fields["genre"].queryset.values_list(
                "slug", "name_tr"
            ) if slug in services.SUBJECTS
        ],
        "chosen": chosen,
        "most_added": services.most_added(),
        "min_readers": services.MIN_READERS,
    }
    if filtering and form.is_valid():
        data = form.cleaned_data
        context["matches"] = services.filter_books(
            request.user,
            genre=data["genre"].slug if data["genre"] else "",
            language=data["language"],
            author=data["author"],
            year_from=data["year_from"],
            year_to=data["year_to"],
            max_pages=data["max_pages"],
        )
    if context["mode"]:
        if context["needs_genres"] and not chosen:
            context["ask_genres"] = True
        else:
            try:
                context["picks"], context["errors"] = services.suggest(request.user, mode, chosen)
            except catalog.SearchLimit as error:
                context["limit_error"] = str(error)
    return render(request, "assistant/index.html", context)
