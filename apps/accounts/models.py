from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy

from config.models import TimeStampedModel


class User(AbstractUser):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Profile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(gettext_lazy("Görünen ad"), max_length=80, blank=True)
    avatar = models.ImageField(upload_to="avatars/", max_length=500, blank=True)
    yearly_goal = models.PositiveIntegerField(gettext_lazy("Yıllık hedef"), null=True, blank=True)
    email_notifications = models.BooleanField(gettext_lazy("E-posta bildirimleri"), default=True)
    language = models.CharField(
        gettext_lazy("Dil"),
        max_length=5,
        choices=settings.LANGUAGES,
        default=settings.LANGUAGE_CODE,
    )

    def __str__(self):
        return self.display_name or self.user.username
