from django.shortcuts import render

from . import services

MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def index(request):
    years = services.years(request.user)
    raw = request.GET.get("yil", "")
    year = int(raw) if raw.isdecimal() and int(raw) in years else years[0]
    data = services.yearly(request.user, year)
    profile = getattr(request.user, "profile", None)
    # Only one goal is stored, so it is shown for the current year only.
    goal = profile.yearly_goal if profile and year == years[0] else None
    return render(request, "stats/index.html", {
        "year": year,
        "years": years,
        "data": data,
        "overall": services.overall(request.user),
        "current_year": year == years[0],
        "goal": goal,
        "goal_percent": min(100, data["books"] * 100 // goal) if goal else 0,
        "monthly": list(zip(MONTHS, data["monthly"], strict=True)),
        "chart": {"labels": MONTHS, "values": data["monthly"]},
    })
