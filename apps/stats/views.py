from django.shortcuts import render
from django.utils.dates import MONTHS_3

from . import services


def index(request):
    years = services.years(request.user)
    raw = request.GET.get("yil", "")
    year = int(raw) if raw.isdecimal() and int(raw) in years else years[0]
    data = services.yearly(request.user, year)
    profile = getattr(request.user, "profile", None)
    # Only one goal is stored, so it is shown for the current year only.
    goal = profile.yearly_goal if profile and year == years[0] else None
    months = [str(MONTHS_3[number].title()) for number in range(1, 13)]
    return render(request, "stats/index.html", {
        "year": year,
        "years": years,
        "data": data,
        "overall": services.overall(request.user),
        "current_year": year == years[0],
        "goal": goal,
        "goal_percent": min(100, data["books"] * 100 // goal) if goal else 0,
        "monthly": list(zip(months, data["monthly"], strict=True)),
        "chart": {"labels": months, "values": data["monthly"]},
    })
