from django.shortcuts import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from settlements.models import Settlement
from settlements.serializers import SettleSerializer, settlement_payload, summary_payload
from settlements.services.closing import settle_accounts
from settlements.services.summary import cents, open_period_summary

SETTLEMENT_RELATED = ("closed_by", "debtor", "creditor")


class SummaryView(APIView):
    """GET /summary — consumption and balance of the open period (RF-8, RF-9)."""

    def get(self, request: Request) -> Response:
        return Response(summary_payload(open_period_summary()))


class SettlementListView(APIView):
    """GET /settlements (history, newest first) · POST /settlements (settle accounts, RF-10)."""

    def get(self, request: Request) -> Response:
        settlements = Settlement.objects.select_related(*SETTLEMENT_RELATED)
        return Response([settlement_payload(settlement) for settlement in settlements])

    def post(self, request: Request) -> Response:
        serializer = SettleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        expected = serializer.validated_data["expected_balance"]
        settlement = settle_accounts(
            request.user,
            expected_debtor_id=expected["debtor"],
            expected_creditor_id=expected["creditor"],
            expected_cents=cents(expected["amount"]),
        )
        return Response(settlement_payload(settlement), status=201)


class SettlementDetailView(APIView):
    def get(self, request: Request, pk: int) -> Response:
        settlement = get_object_or_404(Settlement.objects.select_related(*SETTLEMENT_RELATED), pk=pk)
        return Response(settlement_payload(settlement))
