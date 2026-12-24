from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="clubs"),
    path("ornek/", views.detail, name="club_detail"),
]
