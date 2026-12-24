from django.urls import path

from . import views

urlpatterns = [
    path("profil/", views.profile, name="profile"),
    path("profil/fotograf/", views.avatar, name="avatar"),
    path("profil/sil/", views.delete_account, name="delete_account"),
]
