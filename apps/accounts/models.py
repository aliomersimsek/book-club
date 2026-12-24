from django.contrib.auth.models import AbstractUser
from django.db import models

from config.models import TimeStampedModel


class User(AbstractUser):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Profile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField("Görünen ad", max_length=80, blank=True)
    avatar = models.ImageField(upload_to="avatars/", max_length=500, blank=True)
    yearly_goal = models.PositiveIntegerField("Yıllık hedef", null=True, blank=True)
    email_notifications = models.BooleanField("E-posta bildirimleri", default=True)

    def __str__(self):
        return self.display_name or self.user.username
