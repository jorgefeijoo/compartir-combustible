from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from common.files import private_file_response
from shifts.models import Shift, ShiftChangeRequest
from shifts.serializers import (
    ChangeRequestFilterSerializer,
    DateRangeSerializer,
    OdometerSerializer,
    ShiftCreateSerializer,
    ShiftUpdateSerializer,
    change_request_payload,
    shift_payload,
)
from shifts.services import actions, approvals, odometer, queries


def _shift_or_request(result: Shift | ShiftChangeRequest | None, created: bool = False) -> Response:
    """A proposal for the other person's shift is answered with 202 Accepted (RF-4)."""
    if isinstance(result, ShiftChangeRequest):
        return Response(change_request_payload(result), status=202)
    if result is None:
        return Response(status=204)
    return Response(shift_payload(result), status=201 if created else 200)


class ShiftListView(APIView):
    def get(self, request: Request) -> Response:
        params = DateRangeSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        shifts = list(queries.shifts_between(params.validated_data.get("from"), params.validated_data.get("to")))
        pending = queries.pending_request_ids([shift.id for shift in shifts])
        return Response([shift_payload(shift, pending.get(shift.id)) for shift in shifts])

    def post(self, request: Request) -> Response:
        serializer = ShiftCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = actions.create_shift(request.user, data.get("owner", request.user), data["start"], data["end"])
        return _shift_or_request(result, created=True)


class ShiftDetailView(APIView):
    def get(self, request: Request, pk: int) -> Response:
        shift = get_object_or_404(Shift.objects.select_related("owner"), pk=pk)
        return Response(shift_payload(shift, queries.pending_request_ids([shift.id]).get(shift.id)))

    def patch(self, request: Request, pk: int) -> Response:
        shift = get_object_or_404(Shift.objects.select_related("owner"), pk=pk)
        serializer = ShiftUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return _shift_or_request(actions.update_shift(request.user, shift, **serializer.validated_data))

    def delete(self, request: Request, pk: int) -> Response:
        shift = get_object_or_404(Shift.objects.select_related("owner"), pk=pk)
        return _shift_or_request(actions.delete_shift(request.user, shift))


class ChangeRequestListView(APIView):
    def get(self, request: Request) -> Response:
        params = ChangeRequestFilterSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        requests = queries.change_requests(
            request.user.id, status=data.get("status"), target="for" in data, author="by" in data
        )
        return Response([change_request_payload(item) for item in requests])


class ChangeRequestActionView(APIView):
    """POST /shift-requests/{id}/approve | reject | withdraw."""

    verb: str = ""
    handlers = {"approve": approvals.approve, "reject": approvals.reject, "withdraw": approvals.withdraw}

    def post(self, request: Request, pk: int) -> Response:
        change = get_object_or_404(ShiftChangeRequest, pk=pk)
        change = self.handlers[self.verb](request.user, change)
        return Response(change_request_payload(change))


class OdometerView(APIView):
    """POST /shifts/{id}/departure | return — multipart with km + photo (RF-5, RF-6)."""

    which: str = ""

    def post(self, request: Request, pk: int) -> Response:
        shift = get_object_or_404(Shift.objects.select_related("owner"), pk=pk)
        serializer = OdometerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        km, photo = serializer.validated_data["km"], serializer.validated_data["photo"]
        if self.which == "departure":
            shift, warnings = odometer.register_departure(request.user, shift, km, photo)
        else:
            shift, warnings = odometer.register_return(request.user, shift, km, photo), []
        return Response({**shift_payload(shift), "warnings": warnings})


class ShiftPhotoView(APIView):
    """GET /shifts/{id}/photos/start | end — only for the people of the car (RNF-5)."""

    def get(self, request: Request, pk: int, which: str) -> FileResponse:
        shift = get_object_or_404(Shift, pk=pk)
        return private_file_response(shift.start_photo if which == "start" else shift.end_photo)
