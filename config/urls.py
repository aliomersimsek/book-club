from allauth.account.decorators import secure_admin_login
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from config import views
from config.language import set_language

# Sign in through allauth, so the admin gets the same rate limits as everyone else.
admin.site.login = secure_admin_login(admin.site.login)

urlpatterns = [
    path("dil/", set_language, name="set_language"),
    path("yonetim/", admin.site.urls),
    path("gizlilik/", views.privacy, name="privacy"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("healthz/", views.healthz, name="healthz"),
    path("accounts/", include("allauth.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.library.urls")),
    path("kesfet/", include("apps.assistant.urls")),
    path("kulupler/", include("apps.clubs.urls")),
    path("bildirimler/", include("apps.notifications.urls")),
    path("istatistik/", include("apps.stats.urls")),
]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
