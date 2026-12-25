from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="notifications"),
    path("okundu/", views.read_all, name="read_all_notifications"),
    path("<int:pk>/", views.open_notification, name="open_notification"),
]
