from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from expenses.models import (
    Account,
    AccountAssociation,
    Currency,
    CurrencyConvert,
    Loan,
    Period,
    ProgramTransaction,
    SavingsAccount,
    Subscription,
    Transaction,
    Upload,
    UploadTemplate,
)


class CurrencyMixin:
    def get_currency_code(self, obj):
        currency = getattr(obj, "currency", None)
        return currency.alpha3 if currency is not None else settings.DEFAULT_CURRENCY


class AccountReadSerializer(serializers.ModelSerializer):
    usage_position = serializers.IntegerField(read_only=True, default=None)  # null until next usage refresh

    class Meta:
        model = Account
        fields = "__all__"
        ordering = ["account_type", "name"]


class AccountWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = "__all__"
        ordering = ["account_type", "name"]


class AccountTransferSerializer(serializers.Serializer):
    source_account_id = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
    target_account_id = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())

    def validate(self, data):
        if data["source_account_id"] == data["target_account_id"]:
            raise serializers.ValidationError("source and target accounts must be different")
        return data


class AccountAssociationReadSerializer(serializers.ModelSerializer):
    account = AccountReadSerializer(read_only=True)

    class Meta:
        model = AccountAssociation
        fields = "__all__"
        ordering = ["account__name"]


class AccountAssociationWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountAssociation
        fields = "__all__"
        ordering = ["account__name"]


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = "__all__"


class CurrencyConvertSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurrencyConvert
        fields = "__all__"


class PeriodSerializer(serializers.ModelSerializer):
    """
    Serializer for the Period model.
    """

    total = serializers.SerializerMethodField()

    def get_total(self, obj):
        return {"value": obj.total, "currency": settings.DEFAULT_CURRENCY}

    class Meta:
        model = Period
        fields = "__all__"
        ordering = ["-year", "-month"]


class TransactionReadSerializer(CurrencyMixin, serializers.ModelSerializer):
    """
    Read serializer for Transaction — expands all related objects.
    """

    period = PeriodSerializer(read_only=True)
    account = AccountReadSerializer(read_only=True)
    local_amount = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()

    def get_children(self, obj):
        # parts of a split; the list view nests them under their parent row
        return TransactionReadSerializer(obj.children.all(), many=True).data

    def get_local_amount(self, obj):
        return {"value": obj.local_amount, "currency": self.get_currency_code(obj)}

    def get_amount(self, obj):
        return {"value": obj.amount, "currency": self.get_currency_code(obj)}

    class Meta:
        model = Transaction
        fields = "__all__"


class TransactionWriteSerializer(serializers.ModelSerializer):
    """
    Write serializer for Transaction — accepts FK ids only.
    """

    class Meta:
        model = Transaction
        fields = [
            "id",
            "period",
            "account",
            "currency",
            "amount",
            "local_amount",
            "description",
            "payment_date",
            "identifier",
            "upload",
            "parent",
        ]

    def validate(self, attrs):
        # the current period counts too: a PATCH without "period" must not edit a closed month
        periods = [attrs.get("period"), self.instance and self.instance.period]
        if any(p and p.closed for p in periods):
            raise serializers.ValidationError({"period": "The selected period is closed and cannot be modified."})
        return attrs


# Keep backward-compatible alias
TransactionSerializer = TransactionWriteSerializer


class UploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Upload
        fields = "__all__"


class UploadStep1Serializer(serializers.ModelSerializer):
    class Meta:
        model = Upload
        fields = ["id", "file", "identifier"]


class UploadStep1InputSerializer(serializers.Serializer):
    file = serializers.FileField()
    identifier = serializers.CharField(max_length=50)

    def validate_file(self, value):
        if not value.name.endswith(".csv"):
            raise serializers.ValidationError("File must be a CSV.")
        return value


class UploadStep2Serializer(serializers.Serializer):
    result = serializers.JSONField()
    template = serializers.PrimaryKeyRelatedField(
        queryset=UploadTemplate.objects.all(), required=False, allow_null=True
    )


class UploadTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadTemplate
        fields = ["id", "name", "upload_type", "row_start", "columns", "active"]

    def validate(self, attrs):
        # Same rules as the admin, which run through UploadTemplate.clean()
        columns = attrs.get("columns", getattr(self.instance, "columns", {}))
        try:
            UploadTemplate(columns=columns).clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict) from e
        return attrs


class LoanReaderSerializer(CurrencyMixin, serializers.ModelSerializer):
    amount = serializers.SerializerMethodField()
    monthly_payment = serializers.SerializerMethodField()
    percentage = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()
    remaining_months = serializers.IntegerField(read_only=True)

    def get_amount(self, obj):
        return {"value": obj.amount, "currency": self.get_currency_code(obj)}

    def get_monthly_payment(self, obj):
        return {"value": obj.monthly_payment, "currency": self.get_currency_code(obj)}

    def get_percentage(self, obj):
        return obj.percentage

    def get_end_date(self, obj):
        return obj.end_date.isoformat() if obj.end_date else None

    def get_remaining(self, obj):
        return {"value": obj.remaining_amount, "currency": self.get_currency_code(obj)}

    class Meta:
        model = Loan
        fields = "__all__"


class LoanWriterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = "__all__"


class SubscriptionReaderSerializer(CurrencyMixin, serializers.ModelSerializer):
    monthly_payment = serializers.SerializerMethodField()

    def get_monthly_payment(self, obj):
        return {"value": obj.monthly_payment, "currency": self.get_currency_code(obj)}

    class Meta:
        model = Subscription
        fields = "__all__"


class SubscriptionWriterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = "__all__"


# Keep backward-compatible alias
SubscriptionWriteSerializer = SubscriptionWriterSerializer


class ProgramTransactionReadSerializer(CurrencyMixin, serializers.ModelSerializer):
    account = AccountReadSerializer(read_only=True)
    amount = serializers.SerializerMethodField()

    def get_amount(self, obj):
        return {"value": obj.amount, "currency": self.get_currency_code(obj)}

    class Meta:
        model = ProgramTransaction
        fields = "__all__"


class ProgramTransactionWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramTransaction
        fields = "__all__"


class SavingsAccountSerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source="currency.alpha3", read_only=True)
    template_name = serializers.CharField(source="template.name", read_only=True, default=None)

    class Meta:
        model = SavingsAccount
        fields = ["id", "name", "currency", "currency_code", "template", "template_name", "active"]


class SavingsPeriodSerializer(serializers.Serializer):
    period = serializers.PrimaryKeyRelatedField(queryset=Period.objects.all())


class SavingsSetBalanceSerializer(SavingsPeriodSerializer):
    opening = serializers.DecimalField(max_digits=13, decimal_places=2, required=False)
    real = serializers.DecimalField(max_digits=13, decimal_places=2, required=False, allow_null=True)
