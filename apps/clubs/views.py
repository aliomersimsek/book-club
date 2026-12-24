from django.shortcuts import render

from . import sample_data as data


def index(request):
    return render(request, "clubs/index.html", {
        "club": data.CLUB, "invitations": data.INVITATIONS,
    })


def detail(request):
    return render(request, "clubs/detail.html", {
        "club": data.CLUB,
        "members": data.MEMBERS,
        "meeting": data.MEETING,
        "suggestions": data.SUGGESTIONS,
    })
