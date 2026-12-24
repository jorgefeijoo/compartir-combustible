"""Uploaded photos: where they are stored and how they are validated (RNF-3, RNF-5).

Names are random (no user data in paths) and photos are only served through
authenticated API endpoints, never from a public URL.
"""
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.db.models import Model
from rest_framework import serializers

from common.errors import DomainError


def _random_name(folder: str, filename: str) -> str:
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"{folder}/{uuid4().hex}{extension}"


def odometer_photo_path(instance: Model, filename: str) -> str:
    return _random_name("odometer", filename)


def ticket_photo_path(instance: Model, filename: str) -> str:
    return _random_name("tickets", filename)


class PhotoField(serializers.ImageField):
    """An image (checked with Pillow) of at most settings.PHOTO_MAX_BYTES; bigger is 413."""

    default_error_messages = {
        "required": "La foto es obligatoria.",
        "null": "La foto es obligatoria.",
        "invalid": "No se ha recibido ninguna foto.",
        "empty": "La foto está vacía.",
        "invalid_image": "El archivo no es una imagen válida.",
    }

    def to_internal_value(self, data: UploadedFile) -> UploadedFile:
        size = getattr(data, "size", None)
        if size is not None and size > settings.PHOTO_MAX_BYTES:
            megabytes = settings.PHOTO_MAX_BYTES // (1024 * 1024)
            message = f"La foto supera el tamaño máximo de {megabytes} MB."
            raise DomainError("PHOTO_TOO_LARGE", message, status=413, fields={self.field_name: [message]})
        return super().to_internal_value(data)
