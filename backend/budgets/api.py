from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from budgets.models import Budget, BudgetAssignment
from budgets.services import budget_status, generate_budget
from expenses.models import Period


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
