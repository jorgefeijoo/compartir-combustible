"""Photo uploads: only images, at most 10 MB (spec RNF-3)."""
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from common.photos import PhotoField
from conftest import make_photo

TEN_MB = 10 * 1024 * 1024


class _UploadSerializer(serializers.Serializer):
    photo = PhotoField()


class _UploadView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = _UploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({"ok": True})


def upload(file) -> Response:
    data = {"photo": file} if file is not None else {}
    request = APIRequestFactory().post("/upload", data, format="multipart")
    return _UploadView.as_view()(request)


def test_a_real_image_is_accepted() -> None:
    assert upload(make_photo()).status_code == 200


def test_a_text_file_is_rejected_with_400() -> None:
    response = upload(SimpleUploadedFile("notas.txt", b"no soy una foto", content_type="text/plain"))

    assert response.status_code == 400
    assert response.data["code"] == "VALIDATION_ERROR"
    assert response.data["fields"]["photo"] == ["El archivo no es una imagen válida."]


def test_the_photo_is_required() -> None:
    response = upload(None)

    assert response.status_code == 400
    assert response.data["fields"]["photo"] == ["La foto es obligatoria."]


def test_a_file_over_10_mb_is_rejected_with_413() -> None:
    response = upload(SimpleUploadedFile("enorme.jpg", b"\xff" * (TEN_MB + 1), content_type="image/jpeg"))

    assert response.status_code == 413
    assert response.data["code"] == "PHOTO_TOO_LARGE"
    assert response.data["message"] == "La foto supera el tamaño máximo de 10 MB."


def test_exactly_10_mb_is_not_rejected_for_its_size() -> None:
    response = upload(SimpleUploadedFile("justo.jpg", b"\xff" * TEN_MB, content_type="image/jpeg"))

    assert response.status_code == 400  # not an image, but not too large either
