from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from budgets.models import Budget, BudgetAssignment
from budgets.services import budget_status, generate_budget
from expenses.models import Account, Period


class BudgetAssignmentSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)

    class Meta:
        model = BudgetAssignment
        fields = ["id", "account", "account_name", "amount"]


class BudgetSerializer(serializers.ModelSerializer):
    assignments = BudgetAssignmentSerializer(source="budgetassignment_set", many=True, read_only=True)
    total = serializers.SerializerMethodField()

    def get_total(self, obj):
        return {"value": obj.total, "currency": settings.DEFAULT_CURRENCY}

    class Meta:
        model = Budget
        fields = ["id", "period", "is_active", "total", "assignments"]


class GenerateBudgetSerializer(serializers.Serializer):
    period = serializers.PrimaryKeyRelatedField(queryset=Period.objects.filter(active=True))


class SetAmountSerializer(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.filter(sign=Account.EXPENSE, is_valid=True))
    amount = serializers.DecimalField(max_digits=13, decimal_places=2, min_value=0)


class BudgetViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Budget.objects.select_related("period").prefetch_related("budgetassignment_set__account")
    serializer_class = BudgetSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        period = self.request.query_params.get("period")
        return queryset.filter(period_id=period) if period else queryset

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        """Create or regenerate a period's budget from the last closed periods.

        URL: POST /budgets/generate/  body: {"period": <id>}
        """
        params = GenerateBudgetSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        budget = generate_budget(params.validated_data["period"])
        return Response(self.get_serializer(self.get_queryset().get(pk=budget.pk)).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="status", url_name="status")
    def status_view(self, request, pk=None):
        """Budget vs actual per account, projection to month end. URL: GET /budgets/{id}/status/"""
        data = budget_status(self.get_object(), timezone.localdate())
        data["currency"] = settings.DEFAULT_CURRENCY
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="set_amount", url_name="set-amount")
    def set_amount(self, request, pk=None):
        """Set one account's planned amount (adds the account if it had none). Returns the new status.

        URL: POST /budgets/{id}/set_amount/  body: {"account": <id>, "amount": "<decimal>"}
        """
        budget = self.get_object()
        params = SetAmountSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        BudgetAssignment.objects.update_or_create(
            budget=budget,
            account=params.validated_data["account"],
            defaults={"amount": params.validated_data["amount"]},
        )
        return self.status_view(request, pk)
