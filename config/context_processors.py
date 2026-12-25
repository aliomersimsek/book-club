from django.conf import settings

from apps.notifications.services import unread_count


def app(request):
    context = {"APP_NAME": settings.APP_NAME, "EMAIL_ENABLED": settings.EMAIL_ENABLED}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        # Passed as a callable so pages that do not show it run no query.
        context["unread_notifications"] = lambda: unread_count(user)
        # Only the page that shows it reads the flag, so it survives redirects and partials.
        context["show_install_help"] = lambda: request.session.pop("show_install_help", False)
    return context
