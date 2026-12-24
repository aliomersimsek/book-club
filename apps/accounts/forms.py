from django import forms

from .models import Profile

MAX_AVATAR_BYTES = 4 * 1024 * 1024  # Vercel rejects request bodies over 4.5 MB.
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name", "yearly_goal", "email_notifications")


class AvatarForm(forms.Form):
    avatar = forms.ImageField(
        label="Profil fotoğrafı",
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )

    def clean_avatar(self):
        upload = self.cleaned_data["avatar"]
        if upload.size > MAX_AVATAR_BYTES:
            raise forms.ValidationError("Dosya 4 MB'tan küçük olmalı.")
        if upload.image.format not in ALLOWED_FORMATS:
            raise forms.ValidationError("Yalnızca JPEG, PNG veya WebP yükleyebilirsin.")
        return upload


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
