import logging

from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache

logger = logging.getLogger(__name__)


@never_cache
@login_not_required
def healthz(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check could not reach the database")
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


@login_not_required
def privacy(request):
    return render(request, "privacy.html", {
        "controller": settings.PRIVACY_CONTROLLER,
        "contact": settings.PRIVACY_CONTACT,
    })


@login_not_required
def manifest(request):
    """Lets phones add the site to the home screen with its own name and icon."""
    icons = [
        {"src": static(f"img/icon-{size}.png"), "sizes": f"{size}x{size}", "type": "image/png",
         "purpose": "any maskable"}
        for size in (192, 512)
    ]
    return JsonResponse({
        "name": settings.APP_NAME,
        "short_name": settings.APP_NAME,
        "lang": "tr",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#fafaf9",
        "theme_color": "#ffffff",
        "icons": icons,
    }, content_type="application/manifest+json")
