import re
import time
from datetime import datetime
from decimal import Decimal
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from django.conf import settings
from django.db.models import F, Sum, Value
from django.db.models.functions import Greatest
from rest_framework import status

from expenses.models import AccountAssociation, Currency, CurrencyConvert, Transaction

DOLAR_CODE = "USD"
SCRAPING_ATTEMPTS = 3


def get_real_amount(expense: Transaction) -> float:
    data = (
        CurrencyConvert.objects.filter(currency=expense.currency)
        .annotate(date_diff=Greatest(F("date") - expense.payment_date, Value(expense.payment_date) - F("date")))
        .order_by("date_diff")[:1]
    )
    return expense.account.sign * expense.amount * data.first().exchange


def str_to_date(str_date) -> datetime.date:
    valid_formats = [
        "%Y-%m-%d",
        "%d/%m/%y",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d-%m-%y",
        "%d/%m/%Y %I:%M %p",
        "%d/%m/%y %I:%M %p",
        "%d/%m/%Y %H:%M",
        "%d/%m/%y %H:%M",
    ]

    for format in valid_formats:
        try:
            return datetime.strptime(str_date, format).date()
        except ValueError:
            continue

    raise ValueError(f"Invalid date format: {str_date}")


def get_total_local_amount(filtered) -> Decimal:
    queryset = (
        Transaction.objects.filter(filtered)
        .exclude(account__name=settings.INVALID_ACCOUNT)
        .aggregate(total=Sum("local_amount"))
    )
    return queryset["total"] or 0


def change_account_from_assoc() -> list[dict]:
    """
    Update account associations in transactions based on matching tokens
    and return a summary of changes.
    """
    data = []
    associations = AccountAssociation.objects.select_related("account")

    for association in associations:
        transactions = list(
            Transaction.objects.filter(description__icontains=association.token, period__active=True)
            .exclude(account=association.account)
            .select_related("account")
        )

        if not transactions:
            continue

        data.extend(
            {
                "id": t.id,
                "account_found": association.account.name,
                "account_original": t.account.name,
            }
            for t in transactions
        )

        Transaction.objects.filter(id__in=[t.id for t in transactions]).update(account=association.account)

    return data


def remove_invalid_transactions() -> int:
    invalid_expenses = Transaction.objects.filter(account__name=settings.INVALID_ACCOUNT)
    rows, _ = invalid_expenses.delete()
    return rows


def parse_exchange(html) -> Decimal:
    """Sale rate from the bank page: the element with id SCRAPING_TAG_ID (e.g. "vusd"),
    or else text like "Venta: LPS.26.97"."""
    soup = BeautifulSoup(html, "html.parser")
    if settings.SCRAPING_TAG_ID:
        tag = soup.find(id=settings.SCRAPING_TAG_ID)
        if tag is None:
            raise ValueError(f"No element with id {settings.SCRAPING_TAG_ID!r}")
        text = tag.get_text()
    else:
        m = re.search(r"Venta:\s*LPS\.?([\d.,]+)", soup.get_text())
        if m is None:
            raise ValueError("No 'Venta: LPS.' text found")
        text = m.group(1)
    return Decimal(text.strip().replace(",", ""))


def create_dollar_conversion() -> tuple:
    def _get_exchange() -> Decimal:
        req = Request(settings.SCRAPING_URL, headers={"User-Agent": "Mozilla/5.0"})
        for attempt in range(SCRAPING_ATTEMPTS):  # the bank answers an occasional 500
            try:
                with urlopen(req, timeout=20) as page:
                    return parse_exchange(page.read())
            except HTTPError:
                if attempt == SCRAPING_ATTEMPTS - 1:
                    raise
                time.sleep(2)

    if not CurrencyConvert.objects.filter(date=datetime.today()).exists():
        try:
            exchange = _get_exchange()
        except Exception as e:
            return {"message": f"Problem capturing exchange: {e}"}, status.HTTP_424_FAILED_DEPENDENCY

        currency = Currency.objects.filter(alpha3=DOLAR_CODE).first()

        CurrencyConvert.objects.create(currency=currency, exchange=exchange)

        return {"message": "Exchange created"}, status.HTTP_201_CREATED

    return {"message": "Exchange already exists"}, status.HTTP_204_NO_CONTENT


def missing_rates(items) -> list[str]:
    """Currencies of `items` (objects with .currency) that have no exchange rate, so their
    local amount silently falls back to 1:1. Shown as a warning next to the totals."""
    codes = {i.currency.alpha3 for i in items} - {settings.DEFAULT_CURRENCY}
    rates = CurrencyConvert.objects.filter(currency__alpha3__in=codes)
    with_rate = set(rates.values_list("currency__alpha3", flat=True))
    return sorted(codes - with_rate)
