from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("kutuphane/", views.library, name="library"),
    path("ekle/", views.add_book, name="add_book"),
    path("ekle/ara/", views.search, name="search_books"),
    path("ekle/sec/", views.pick_book, name="pick_book"),
    path("ekle/tara/", views.scan_code, name="scan_code"),
    path("kitap/<int:pk>/kaldir/", views.remove_book, name="remove_book"),
    path("kitap/<int:pk>/", views.book_detail, name="book_detail"),
    path("kitap/<int:pk>/sayfa/", views.update_progress, name="update_progress"),
    path("kitap/<int:pk>/raf/", views.update_status, name="update_status"),
    path("kitap/<int:pk>/sayfa-sayisi/", views.update_page_count, name="update_page_count"),
    path("kitap/<int:pk>/puan/", views.update_rating, name="update_rating"),
    path("kitap/<int:pk>/yorum/", views.update_review, name="update_review"),
    path("kitap/<int:pk>/tarih/", views.update_finished_date, name="update_finished_date"),
]
