from datetime import timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import connection, models
from django.db.models import F, Value
from django.db.models.functions import Greatest
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from expenses.mixins import CreationModificationDateMixin


class Period(models.Model):
    month = models.IntegerField(_("Mes"))
    year = models.IntegerField(_("Año"))
    closed = models.BooleanField(_("Solo lectura"), default=False)
    total = models.DecimalField(_("Monto total"), max_digits=13, decimal_places=2, default=0)
    active = models.BooleanField(_("Es visible"), default=True)

    class Meta:
        verbose_name = _("Periodo")
        verbose_name_plural = _("Periodos")
        unique_together = ("month", "year")

    def __str__(self) -> str:
        return f"{self.year}-{self.month:02}"

    @staticmethod
    def get_period_from_date(payment_date):
        try:
            return Period.objects.get(year=payment_date.year, month=payment_date.month)
        except Period.DoesNotExist:
            return None


class Currency(models.Model):
    name = models.CharField(_("Nombre"), max_length=100)
    alpha3 = models.CharField(_("Codigo alpha-3"), max_length=3, blank=True, null=True)

    class Meta:
        verbose_name = _("Moneda")
        verbose_name_plural = _("Monedas")

    def __str__(self) -> str:
        return self.name


class CurrencyConvert(models.Model):
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    exchange = models.DecimalField(_("Tasa de conversión"), max_digits=10, decimal_places=4)
    date = models.DateField(_("Fecha de conversión"), auto_now_add=True)

    class Meta:
        verbose_name = _("Conversion de moneda")
        verbose_name_plural = _("Conversiones de monedas")

    def __str__(self) -> str:
        return f"{self.date} > {self.currency}"


class Account(models.Model):
    EXPENSE = -1
    INCOME = 1
    SIGN_TYPE = (
        (EXPENSE, "Gasto (-)"),
        (INCOME, "Ingreso (+)"),
    )
    FIXED = "FIX"
    VARIABLE = "VAR"
    ACCOUNT_TYPE = (
        (FIXED, "Fijo"),
        (VARIABLE, "Variable"),
    )
    name = models.CharField(_("Nombre"), max_length=100)
    sign = models.IntegerField(_("Signo"), choices=SIGN_TYPE)
    account_type = models.CharField(_("Tipo de cuenta"), max_length=5, choices=ACCOUNT_TYPE, default=VARIABLE)
    # False: transactions kept but left out of totals, dashboard and listing (card payments, own transfers).
    is_valid = models.BooleanField(_("Válida"), default=True)
    # Key into ACCOUNT_ICONS in frontend/package/src/_shared/components/AccountIcon.tsx; blank = default icon.
    icon = models.CharField(_("Icono"), max_length=50, blank=True, default="")

    class Meta:
        verbose_name = _("Cuenta")
        verbose_name_plural = _("Cuentas")

    def __str__(self) -> str:
        _sign = "-" if self.sign == -1 else "+"
        return f"{self.name} [{_sign}{self.account_type}]"


class Accountable(CreationModificationDateMixin):
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    amount = models.DecimalField(_("Monto"), max_digits=13, decimal_places=2)

    class Meta:
        abstract = True

    def __str__(self) -> str:
        return f"{self.period} => {self.account}: {self.currency.alpha3} {self.amount}"

    @property
    def amount_str(self):
        return f"{self.currency.alpha3} {self.amount}"


def expense_upload_path(instance, filename):
    now = timezone.now()
    return f"expenses/{now.strftime('%Y/%m')}/{filename}"


class Upload(CreationModificationDateMixin):
    class UploadType(models.TextChoices):
        CREDIT_CARD = "CREDIT_CARD", _("Tarjeta de crédito")
        SAVINGS_ACCOUNT = "SAVINGS_ACCOUNT", _("Cuenta de ahorros")

    class UploadStatus(models.TextChoices):
        PENDING = "PENDING", _("Pendiente")
        PROCESSING = "PROCESSING", _("En proceso")
        DONE = "DONE", _("Hecho")
        FAILED = "FAILED", _("Fallida")

    file = models.FileField(_("Archivo"), blank=True, null=True, upload_to=expense_upload_path)
    identifier = models.CharField(_("Identificador"), max_length=50, blank=True, null=True)
    result = models.JSONField(_("Resultado"), blank=True, null=True)
    start_date = models.DateField(_("Fecha de inicio"), default=timezone.now, blank=True, null=True)
    end_date = models.DateField(_("Fecha de fin"), default=timezone.now, blank=True, null=True)
    fails = models.JSONField(_("Errores"), blank=True, null=True)
    upload_status = models.CharField(
        _("Estado de la subida"),
        max_length=20,
        choices=UploadStatus.choices,
        default=UploadStatus.PENDING,
        blank=True,
        null=True,
    )
    template = models.ForeignKey(
        "UploadTemplate", verbose_name=_("Plantilla"), on_delete=models.SET_NULL, blank=True, null=True
    )

    class Meta:
        verbose_name = _("Subida de archivo")
        verbose_name_plural = _("Subidas de archivos")

    def __str__(self) -> str:
        return str(self.file.name)


class UploadTemplate(CreationModificationDateMixin):
    """How to read a bank's CSV, picked by hand on upload. When a bank changes its format, add a new template."""

    name = models.CharField(_("Nombre"), max_length=100)
    upload_type = models.CharField(_("Tipo de subida"), max_length=50, choices=Upload.UploadType.choices)
    row_start = models.PositiveIntegerField(_("Fila inicial"), default=0)
    columns = models.JSONField(
        _("Columnas"),
        default=dict,
        help_text=_(
            'Columnas 1-based. Ej: {"date": 1, "description": 4, "currencyCol": 5, "amounts": '
            '[{"col": 6, "kind": "expense"}, {"col": 7, "kind": "income", "currency": "USD"}]}. '
            "0 = la columna no existe en el archivo. currencyCol y currency son opcionales; "
            "sin ellas se usa la moneda escrita en el monto o la default."
        ),
    )
    active = models.BooleanField(_("Activa"), default=True)

    class Meta:
        verbose_name = _("Plantilla de subida")
        verbose_name_plural = _("Plantillas de subida")
        ordering = ["-created"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_upload_type_display()})"

    def clean(self):
        cols = self.columns if isinstance(self.columns, dict) else {}

        def is_col(value):
            return isinstance(value, int) and value >= 1

        errors = [
            f"'{key}' must be a column number >= 1" for key in ("date", "description") if not is_col(cols.get(key))
        ]
        if cols.get("currencyCol", 0) != 0 and not is_col(cols["currencyCol"]):
            errors.append("'currencyCol' must be a column number >= 1, or 0 when the file has none")
        amounts = cols.get("amounts")
        if not isinstance(amounts, list) or not amounts:
            errors.append("'amounts' needs at least one column")
        else:
            for i, amount in enumerate(amounts):
                if not isinstance(amount, dict) or not is_col(amount.get("col")):
                    errors.append(f"amounts[{i}].col must be a column number >= 1")
                elif amount.get("kind") not in ("expense", "income"):
                    errors.append(f"amounts[{i}].kind must be 'expense' or 'income'")
        if errors:
            raise ValidationError({"columns": errors})


class TransactionQuerySet(models.QuerySet):
    def valid(self):
        # a split transaction counts through its children, never itself
        return self.filter(account__is_valid=True, children__isnull=True)


class Transaction(Accountable):
    objects = TransactionQuerySet.as_manager()

    description = models.CharField(_("Descripción"), max_length=255, blank=True, null=True)
    payment_date = models.DateField(_("Fecha de pago"), default=timezone.now, blank=True, null=True)
    local_amount = models.DecimalField(_("Monto local"), max_digits=13, decimal_places=2, default=0, editable=False)
    identifier = models.CharField(max_length=64, blank=True, null=True)
    upload = models.ForeignKey(
        Upload,
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    parent = models.ForeignKey(
        "self",
        verbose_name=_("Transacción padre"),
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name="children",
        help_text=_("Si una transacción del banco cubre varias cuentas, sus partes la apuntan como padre."),
    )

    class Meta:
        verbose_name = _("Transacción")
        verbose_name_plural = _("Transacciones")

    def __str__(self) -> str:
        return super().__str__()

    @property
    def get_local_amount(self) -> Decimal:
        data = (
            CurrencyConvert.objects.filter(
                currency=self.currency,
                date__lte=self.payment_date + timedelta(days=settings.CURRENCY_CONVERT_DAYS_RANGE),
                date__gte=self.payment_date - timedelta(days=settings.CURRENCY_CONVERT_DAYS_RANGE),
            )
            .annotate(date_difference=Greatest(F("date") - self.payment_date, Value(self.payment_date) - F("date")))
            .order_by("date_difference")
            .values("exchange")[:1]
        )
        exchange = data[0]["exchange"] if data else 1
        return Decimal(self.amount) * Decimal(self.account.sign) * Decimal(exchange)

    def save(self, *args, **kwargs):
        self.local_amount = self.get_local_amount
        super().save(*args, **kwargs)


class ProgramTransaction(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    amount = models.DecimalField(_("Monto"), max_digits=13, decimal_places=2)
    name = models.CharField(_("Nombre"), max_length=100)
    start_date = models.DateField(_("Fecha de inicio"), default=timezone.now, blank=True, null=True)
    end_date = models.DateField(_("Fecha de fin"), default=timezone.now, blank=True, null=True)
    active = models.BooleanField(_("Programado"), default=True)

    class Meta:
        verbose_name = _("Transacción programada")
        verbose_name_plural = _("Transacciones programadas")

    def __str__(self) -> str:
        return f"{self.name}"


class AccountAssociation(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    token = models.CharField(_("Token para asociar"), max_length=100)

    class Meta:
        verbose_name = _("Asociacion de cuenta")
        verbose_name_plural = _("Asociaciones de cuentas")

    def __str__(self) -> str:
        return f"{self.account.name} -> {self.token}"


class Loan(models.Model):
    description = models.CharField(_("Descripción"), max_length=255)
    amount = models.DecimalField(_("Monto"), max_digits=13, decimal_places=2)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT)
    start_date = models.DateField(_("Fecha de inicio"), default=timezone.now, blank=True, null=True)
    monthly_payment = models.DecimalField(_("Pago mensual"), max_digits=13, decimal_places=2)
    months = models.SmallIntegerField(_("Meses"), default=0)
    is_active = models.BooleanField(_("Activo"), default=True)
    bank = models.CharField(_("Banco"), max_length=100)

    class Meta:
        verbose_name = _("Préstamo")
        verbose_name_plural = _("Préstamos")

    def __str__(self) -> str:
        return f"{self.bank} - {self.description} ({self.monthly_payment})"

    @property
    def end_date(self):
        return self.start_date + relativedelta(months=self.months)

    @property
    def remaining_months(self) -> int:
        """Whole months left until end_date (partial months are not counted)."""
        today = timezone.now().date()
        if self.end_date <= today:
            return 0
        diff = relativedelta(self.end_date, today)
        return diff.years * 12 + diff.months

    @property
    def remaining_amount(self) -> Decimal:
        """Approximate amount still owed, in the loan's currency: monthly payment x months left."""
        return self.monthly_payment * self.remaining_months

    @property
    def percentage(self):
        start_date = self.start_date
        end_date = self.end_date
        if start_date > end_date:
            start_date, end_date = (
                end_date,
                start_date,
            )  # Ensure start_date is before end_date

        total_months = (end_date - start_date).days
        months_elapsed = (timezone.now().date() - start_date).days
        return min(round(months_elapsed * 100.0 / total_months), 100)

    @property
    def get_local_monthly_payment(self):
        currency_convert = (
            CurrencyConvert.objects.filter(
                currency=self.currency,
            )
            .order_by("-date")
            .only("exchange")
            .first()
        )
        exchange = currency_convert.exchange if currency_convert else Decimal(1)
        return self.monthly_payment * exchange


class Subscription(models.Model):
    MOVIES = "MOVIES"
    MUSIC = "MUSIC"
    BOOKS = "BOOKS"
    OTHER = "OTHER"
    SUBSCRIPTION_TYPE = (
        (MOVIES, "Películas"),
        (MUSIC, "Música"),
        (BOOKS, "Libros"),
        (OTHER, "Otros"),
    )
    name = models.CharField(_("Nombre"), max_length=100)
    subscription_type = models.CharField(_("Tipo"), max_length=10, choices=SUBSCRIPTION_TYPE, default=MOVIES)
    is_active = models.BooleanField(_("Activo"), default=True)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT)
    monthly_payment = models.DecimalField(_("Pago mensual"), max_digits=13, decimal_places=2)

    class Meta:
        verbose_name = _("Suscripción")
        verbose_name_plural = _("Suscripciones")

    def __str__(self) -> str:
        return f"{self.name} - {self.subscription_type}"

    @property
    def get_local_monthly_payment(self):
        currency_convert = (
            CurrencyConvert.objects.filter(
                currency=self.currency,
            )
            .order_by("-date")
            .only("exchange")
            .first()
        )
        exchange = currency_convert.exchange if currency_convert else Decimal(1)
        return self.monthly_payment * exchange


class SavingsAccount(models.Model):
    """A real bank account holding cash. Not an Account: that one is a category."""

    name = models.CharField(_("Nombre"), max_length=100)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT)
    # ponytail: one template per account; if a bank changes its CSV format, point this at the new template
    # (older periods then lose their movements). Upgrade: many templates per account when that happens.
    template = models.ForeignKey(
        UploadTemplate,
        verbose_name=_("Plantilla"),
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        limit_choices_to={"upload_type": Upload.UploadType.SAVINGS_ACCOUNT},
    )
    active = models.BooleanField(_("Activa"), default=True)

    class Meta:
        verbose_name = _("Cuenta de ahorro")
        verbose_name_plural = _("Cuentas de ahorro")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.currency.alpha3})"


class SavingsBalance(models.Model):
    """Opening balance of one savings account for one period, typed from the bank statement.

    Never a Transaction: it would count as income in every total. The month's movements
    come from the uploads with the account's template, so calculated = opening + movements.
    `real` is what the bank says: uploads rarely catch every operation, so both are kept.
    """

    account = models.ForeignKey(SavingsAccount, on_delete=models.CASCADE)
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    opening = models.DecimalField(_("Saldo inicial"), max_digits=13, decimal_places=2, default=0)
    real = models.DecimalField(_("Saldo real"), max_digits=13, decimal_places=2, blank=True, null=True)

    class Meta:
        unique_together = ("account", "period")
        verbose_name = _("Saldo de ahorro")
        verbose_name_plural = _("Saldos de ahorro")

    def __str__(self) -> str:
        return f"{self.period} => {self.account}: {self.opening}"


class AccountUsage(models.Model):
    """Read-only materialized view (migration 0008): accounts ranked by transaction count, then name."""

    account = models.OneToOneField(
        Account, primary_key=True, on_delete=models.DO_NOTHING, related_name="usage", db_column="account_id"
    )
    usage = models.IntegerField()
    position = models.IntegerField()

    class Meta:
        managed = False
        db_table = "expenses_account_usage"

    @classmethod
    def refresh(cls):
        with connection.cursor() as cursor:
            cursor.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {cls._meta.db_table}")


class EmailVerification(models.Model):
    """8-digit sign-up code sent by email. Verified users still wait for an admin to activate them."""

    CODE_TTL = timedelta(minutes=15)
    MAX_ATTEMPTS = 5

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_verification")
    code_hash = models.CharField(max_length=128)
    sent_at = models.DateTimeField(default=timezone.now)
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} ({'verified' if self.verified_at else 'pending'})"
