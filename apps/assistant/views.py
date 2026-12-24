from django.shortcuts import render

from apps.catalog.models import Genre

from . import sample_data as data


def index(request):
    return render(request, "assistant/index.html", {
        "chat": data.CHAT,
        "chat_book": data.CHAT_BOOK,
        "recommendations": data.RECOMMENDATIONS,
        "popular": data.POPULAR,
        "popular_source": data.POPULAR_SOURCE,
        "genres": Genre.objects.all(),
    })
