from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect, render
from django.utils.translation import gettext
from django.views.decorators.http import require_POST

from apps.stats import badges

from . import services
from .forms import AvatarForm, DeleteAccountForm, ProfileForm
from .models import Profile


def _profile(user):
    return Profile.objects.get_or_create(user=user)[0]


def profile(request):
    instance = _profile(request.user)
    form = ProfileForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        badges.award(request.user)
        messages.success(request, gettext("Profilin güncellendi."))
        return redirect("profile")
    return render(request, "accounts/profile.html", {
        "form": form, "avatar_form": AvatarForm(), "profile": instance,
        "badges": badges.overview(request.user),
    })


@require_POST
def avatar(request):
    instance = _profile(request.user)
    if "remove" in request.POST:
        services.remove_avatar(instance)
        messages.success(request, gettext("Fotoğrafın kaldırıldı."))
        return redirect("profile")
    form = AvatarForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, form.errors["avatar"][0])
        return redirect("profile")
    try:
        services.set_avatar(instance, form.cleaned_data["avatar"])
        messages.success(request, gettext("Fotoğrafın güncellendi."))
    except services.AccountError as error:
        messages.error(request, str(error))
    return redirect("profile")


def delete_account(request):
    user = request.user
    form = DeleteAccountForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.delete_account(user)
        except services.AccountError as error:
            messages.error(request, str(error))
            return redirect("delete_account")
        logout(request)
        messages.success(request, gettext("Hesabın ve kişisel verilerin silindi."))
        return redirect("account_login")
    return render(request, "accounts/delete.html", {"form": form})
