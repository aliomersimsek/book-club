from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="clubs"),
    path("davet/<str:token>/", views.join_link, name="join_link"),
    path("davetiye/<int:pk>/", views.answer_invitation, name="answer_invitation"),
    path("<int:pk>/", views.detail, name="club_detail"),
    path("<int:pk>/basla/", views.start_reading, name="start_club_reading"),
    path("<int:pk>/kitap/", views.set_book, name="set_club_book"),
    path("<int:pk>/toplanti/", views.save_meeting, name="save_meeting"),
    path("<int:pk>/toplanti/iptal/", views.cancel_meeting, name="cancel_meeting"),
    path("<int:pk>/oneri/", views.add_suggestion, name="add_suggestion"),
    path("<int:pk>/oneri/<int:suggestion_pk>/puan/", views.rate_suggestion,
         name="rate_suggestion"),
    path("<int:pk>/oneri/<int:suggestion_pk>/sec/", views.select_suggestion,
         name="select_suggestion"),
    path("<int:pk>/oneri/<int:suggestion_pk>/kaldir/", views.archive_suggestion,
         name="archive_suggestion"),
    path("<int:pk>/davet/", views.invite, name="invite_member"),
    path("<int:pk>/baglanti/", views.create_link, name="create_invite_link"),
    path("<int:pk>/davet/<int:invitation_pk>/iptal/", views.cancel_invitation,
         name="cancel_invitation"),
    path("<int:pk>/uye/<int:user_pk>/cikar/", views.remove_member, name="remove_member"),
    path("<int:pk>/uye/<int:user_pk>/devret/", views.transfer, name="transfer_club"),
    path("<int:pk>/ayril/", views.leave, name="leave_club"),
    path("<int:pk>/sil/", views.delete, name="delete_club"),
]
