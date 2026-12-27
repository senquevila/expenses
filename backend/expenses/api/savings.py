from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from expenses.models import SavingsAccount, SavingsBalance
from expenses.serializers import SavingsAccountSerializer, SavingsPeriodSerializer, SavingsSetBalanceSerializer
from expenses.services.savings import savings_status


class SavingsAccountViewSet(viewsets.ModelViewSet):
    queryset = SavingsAccount.objects.select_related("currency")
    serializer_class = SavingsAccountSerializer

    def status_response(self, period):
        data = savings_status(period)
        data["local_currency"] = settings.DEFAULT_CURRENCY
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="status", url_name="status")
    def status_view(self, request):
        """Cash per account for a period. URL: GET /savings_accounts/status/?period=<id>"""
        params = SavingsPeriodSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        return self.status_response(params.validated_data["period"])

    @action(detail=True, methods=["post"], url_path="set_balance", url_name="set-balance")
    def set_balance(self, request, pk=None):
        """Set the opening and/or real balance for a period (only the fields sent). Returns the period's status.

        URL: POST /savings_accounts/{id}/set_balance/
        body: {"period": <id>, "opening": "<decimal>", "real": "<decimal>"|null}
        """
        params = SavingsSetBalanceSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        data = dict(params.validated_data)
        period = data.pop("period")
        SavingsBalance.objects.update_or_create(account=self.get_object(), period=period, defaults=data)
        return self.status_response(period)
