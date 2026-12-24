from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from config import views

urlpatterns = [
    path("healthz/", views.healthz, name="healthz"),
    path("accounts/", include("allauth.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.library.urls")),
    path("asistan/", include("apps.assistant.urls")),
    path("kulupler/", include("apps.clubs.urls")),
    path("bildirimler/", include("apps.notifications.urls")),
    path("istatistik/", include("apps.stats.urls")),
]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
