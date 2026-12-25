from allauth.account.forms import AddEmailForm
from allauth.account.models import EmailAddress
from django import forms
from django.utils.translation import gettext, gettext_lazy

from config.images import PhotoField

from .models import Profile, User


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name", "yearly_goal")


class AvatarForm(forms.Form):
    avatar = PhotoField(label=gettext_lazy("Profil fotoğrafı"))


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label=gettext_lazy("Parolan"), widget=forms.PasswordInput, strip=False
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError(gettext("Parola hatalı."))
        return password


class ChangeEmailForm(AddEmailForm):
    def clean_email(self):
        email = super().clean_email()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError(gettext("Bu e-posta adresi başka bir hesapta kayıtlı."))
        return email

    def save(self, request):
        # allauth replaces the last unverified address, which would drop the one in use
        # (sign-up does not verify) and leave the account without any until the link is opened.
        EmailAddress.objects.filter(user=self.user, email__iexact=self.user.email).update(
            verified=True, primary=True
        )
        return super().save(request)
