import base64
import binascii
import uuid

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """Image field that accepts data:image/...;base64,... strings from React."""

    def to_internal_value(self, data):
        if isinstance(data, str):
            if not data:
                raise serializers.ValidationError("Изображение не может быть пустым.")
            if ";base64," in data:
                header, encoded = data.split(";base64,", 1)
                extension = header.split("/")[-1].split(";")[0].lower()
                if extension == "jpeg":
                    extension = "jpg"
                try:
                    decoded = base64.b64decode(encoded, validate=True)
                except (binascii.Error, ValueError):
                    raise serializers.ValidationError("Некорректная base64-строка.")
                data = ContentFile(decoded, name=f"{uuid.uuid4().hex}.{extension}")
        return super().to_internal_value(data)
