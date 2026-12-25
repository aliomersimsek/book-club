"""Interface language: the visitor's own choice, Turkish otherwise (never the browser's)."""

from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponseRedirect
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

CODES = {code for code, _ in settings.LANGUAGES}


def choose(request):
    code = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
    if code in CODES:
        return code
    # A new device has no cookie yet; the account remembers.
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        if profile and profile.language in CODES:
            return profile.language
    return settings.LANGUAGE_CODE


class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        with translation.override(choose(request)):
            request.LANGUAGE_CODE = translation.get_language()
            return self.get_response(request)


@login_not_required
@require_POST
def set_language(request):
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        target = "/"
    response = HttpResponseRedirect(target)
    code = request.POST.get("language")
    if code in CODES:
        response.set_cookie(
            settings.LANGUAGE_COOKIE_NAME,
            code,
            max_age=60 * 60 * 24 * 365,
            samesite="Lax",
            secure=request.is_secure(),
        )
        profile = getattr(request.user, "profile", None) if request.user.is_authenticated else None
        if profile:
            profile.language = code
            profile.save(update_fields=["language", "updated_at"])
    return response
