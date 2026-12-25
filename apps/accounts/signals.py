from allauth.account.signals import user_signed_up
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import get_language

from .models import Profile, User


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        Profile.objects.get_or_create(user=instance)


@receiver(user_signed_up)
def offer_install_help(sender, request, user, **kwargs):
    request.session["show_install_help"] = True
    # Keep the language picked on the sign-up screen for later notifications.
    Profile.objects.filter(user=user).update(language=get_language() or settings.LANGUAGE_CODE)
