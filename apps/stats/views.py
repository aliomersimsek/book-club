from django.shortcuts import render

from .sample_data import BADGES, YEARS

MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def index(request):
    raw = request.GET.get("yil", "")
    year = int(raw) if raw.isdecimal() and int(raw) in YEARS else max(YEARS)
    data = YEARS[year]
    return render(request, "stats/index.html", {
        "year": year,
        "years": sorted(YEARS, reverse=True),
        "data": data,
        "goal_percent": min(100, round(data["books"] * 100 / data["goal"])),
        "monthly": list(zip(MONTHS, data["monthly"], strict=True)),
        "chart": {"labels": MONTHS, "values": data["monthly"]},
        "badges": BADGES,
    })
