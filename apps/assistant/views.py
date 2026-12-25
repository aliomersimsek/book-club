from django.shortcuts import render
from django.utils.translation import gettext_lazy

from apps.catalog import services as catalog
from apps.catalog.external import SourceError
from apps.library.models import UserBook

from . import services
from .forms import FilterForm

MODES = {"read": gettext_lazy("Okuduklarıma göre"), "library": gettext_lazy("Kütüphaneme göre")}


def _search_outside(user, context, filters, genre_name):
    """Fill in both sources; one failing does not hide the other."""
    try:
        catalog.check_search_limit(user)
    except catalog.SearchLimit as error:
        context["outside_errors"] = [str(error)]
        return
    context["outside_errors"] = errors = []
    try:
        context["online"] = services.online_matches(skip=context["matches"], **filters)
    except SourceError as error:
        errors.append(str(error))
    try:
        context["google"] = services.google_matches(
            genre=filters["genre"], genre_name=genre_name.lower(),
            language=filters["language"], author=filters["author"],
        )
    except SourceError as error:
        errors.append(str(error))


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
        genre = data["genre"]
        filters = {**data, "genre": genre.slug if genre else ""}
        context["matches"] = services.filter_books(request.user, **filters)
        if genre or data["author"].strip():
            _search_outside(request.user, context, filters, genre.name_tr if genre else "")
    if context["mode"]:
        if context["needs_genres"] and not chosen:
            context["ask_genres"] = True
        else:
            try:
                context["picks"], context["errors"] = services.suggest(request.user, mode, chosen)
            except catalog.SearchLimit as error:
                context["limit_error"] = str(error)
    return render(request, "assistant/index.html", context)
