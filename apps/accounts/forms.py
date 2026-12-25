from django import forms

from config.images import PhotoField

from .models import Profile


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name", "yearly_goal", "email_notifications")


class AvatarForm(forms.Form):
    avatar = PhotoField(label="Profil fotoğrafı")


class DeleteAccountForm(forms.Form):
    password = forms.CharField(label="Parolan", widget=forms.PasswordInput, strip=False)

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("Parola hatalı.")
        return password
