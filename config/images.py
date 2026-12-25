"""Validation and re-encoding of uploaded pictures."""

import io

from django import forms
from django.core.files.base import ContentFile
from django.utils.translation import gettext
from PIL import Image, ImageOps

MAX_UPLOAD_BYTES = 4 * 1024 * 1024  # Vercel rejects request bodies over 4.5 MB.
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageError(Exception):
    pass


class PhotoField(forms.ImageField):
    widget = forms.FileInput(
        attrs={"accept": "image/jpeg,image/png,image/webp", "data-shrink": True}
    )

    def clean(self, data, initial=None):
        upload = super().clean(data, initial)
        if upload:
            if upload.size > MAX_UPLOAD_BYTES:
                raise forms.ValidationError(gettext("Dosya 4 MB'tan küçük olmalı."))
            if upload.image.format not in ALLOWED_FORMATS:
                raise forms.ValidationError(
                    gettext("Yalnızca JPEG, PNG veya WebP yükleyebilirsin.")
                )
        return upload


def reencode(upload, max_size):
    """Return a fresh JPEG: applies the orientation, then drops EXIF (including location)."""
    try:
        upload.seek(0)
        with Image.open(upload) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise ImageError(gettext("Fotoğraf okunamadı.")) from error
    image.thumbnail((max_size, max_size))
    flat = Image.new("RGB", image.size, "white")
    flat.paste(image, mask=image)
    buffer = io.BytesIO()
    flat.save(buffer, "JPEG", quality=85)
    return ContentFile(buffer.getvalue())
