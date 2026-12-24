from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from common.files import private_file_response
from fuel import services
from fuel.models import Refuel
from fuel.serializers import RefuelInputSerializer, refuel_payload


class RefuelListView(APIView):
    def get(self, request: Request) -> Response:
        return Response([refuel_payload(refuel) for refuel in services.open_period_refuels()])

    def post(self, request: Request) -> Response:
        serializer = RefuelInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refuel = services.create_refuel(request.user, **serializer.validated_data)
        return Response(refuel_payload(refuel), status=201)


class RefuelDetailView(APIView):
    def patch(self, request: Request, pk: int) -> Response:
        refuel = get_object_or_404(Refuel.objects.select_related("paid_by"), pk=pk)
        serializer = RefuelInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        refuel = services.update_refuel(request.user, refuel, **serializer.validated_data)
        return Response(refuel_payload(refuel))

    def delete(self, request: Request, pk: int) -> Response:
        services.delete_refuel(request.user, get_object_or_404(Refuel, pk=pk))
        return Response(status=204)


class RefuelTicketView(APIView):
    """GET /refuels/{id}/ticket — only for the people of the car (RNF-5)."""

    def get(self, request: Request, pk: int) -> FileResponse:
        return private_file_response(get_object_or_404(Refuel, pk=pk).ticket_photo)
