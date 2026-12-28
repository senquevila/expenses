# django imports
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

# models import
from expenses.models import AccountUsage, ProgramTransaction, Transaction
from expenses.serializers import (
    ProgramTransactionReadSerializer,
    ProgramTransactionWriteSerializer,
    TransactionReadSerializer,
    TransactionWriteSerializer,
)


class TransactionViewSet(viewsets.ModelViewSet):
    queryset = Transaction.objects.all()
    filter_backends = [OrderingFilter]
    ordering_fields = ["payment_date", "amount", "local_amount", "created"]
    ordering = ["-payment_date", "-created"]

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return TransactionReadSerializer
        return TransactionWriteSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        year = self.request.query_params.get("year")
        month = self.request.query_params.get("month")
        upload = self.request.query_params.get("upload")
        # invalid accounts only drop out of listings; detail actions and the upload review must still reach them
        if self.action == "list" and upload is None:
            queryset = queryset.valid()
        account = self.request.query_params.get("account")
        period = self.request.query_params.get("period")

        if year is not None:
            try:
                queryset = queryset.filter(payment_date__year=int(year))
            except (TypeError, ValueError):
                raise ValidationError({"year": "Must be a valid integer."})

        if month is not None:
            try:
                queryset = queryset.filter(payment_date__month=int(month))
            except (TypeError, ValueError):
                raise ValidationError({"month": "Must be a valid integer."})

        if upload is not None:
            try:
                queryset = queryset.filter(upload_id=int(upload))
            except (TypeError, ValueError):
                raise ValidationError({"upload": "Must be a valid integer."})

        if period is not None:
            try:
                queryset = queryset.filter(period_id=int(period))
            except (TypeError, ValueError):
                raise ValidationError({"period": "Must be a valid integer."})

        if account is not None:
            try:
                queryset = queryset.filter(account_id=int(account))
            except (TypeError, ValueError):
                raise ValidationError({"account": "Must be a valid integer."})

        # between filter: either bound may be omitted, both inclusive
        for param, lookup in (("date_from", "payment_date__gte"), ("date_to", "payment_date__lte")):
            value = self.request.query_params.get(param)
            if value:
                try:
                    queryset = queryset.filter(**{lookup: date.fromisoformat(value)})
                except ValueError:
                    raise ValidationError({param: "Must be a date in YYYY-MM-DD format."})

        description = self.request.query_params.get("description")
        if description:
            queryset = queryset.filter(description__icontains=description)

        return queryset

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        total = self.filter_queryset(self.get_queryset()).aggregate(total=Sum("local_amount"))["total"]
        response.data["total"] = {"value": total or Decimal(0), "currency": settings.DEFAULT_CURRENCY}
        return response

    def create(self, request, *args, **kwargs):
        # respond with the expanded read shape the frontend parses
        response = super().create(request, *args, **kwargs)
        response.data = TransactionReadSerializer(Transaction.objects.get(pk=response.data["id"])).data
        return response

    # ponytail: deletes don't refresh; the refresh_account_usage program catches up
    def perform_create(self, serializer):
        super().perform_create(serializer)
        AccountUsage.refresh()

    def perform_update(self, serializer):
        super().perform_update(serializer)
        AccountUsage.refresh()

    def destroy(self, request, *args, **kwargs):
        transaction = self.get_object()
        if transaction.period.closed:
            return Response(
                {"detail": "The selected period is closed and cannot be modified."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


class ProgramTransactionViewSet(viewsets.ModelViewSet):
    queryset = ProgramTransaction.objects.all()
    filter_backends = [OrderingFilter]
    ordering_fields = ["start_date", "end_date", "amount"]
    ordering = ["-start_date"]

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return ProgramTransactionReadSerializer
        return ProgramTransactionWriteSerializer
