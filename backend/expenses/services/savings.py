from decimal import Decimal

from django.db.models import F, Sum

from expenses.models import CurrencyConvert, SavingsAccount, SavingsBalance, Transaction
from expenses.utils.tools import missing_rates


def latest_rate(currency) -> Decimal:
    rate = (
        CurrencyConvert.objects.filter(currency=currency).order_by("-date").values_list("exchange", flat=True).first()
    )
    return rate or Decimal(1)


def movements(account: SavingsAccount, period) -> Decimal:
    """Net of the period's transactions from uploads with the account's template, in its currency.

    Invalid accounts (own transfers, card payments) count too: they still move the cash.
    """
    if not account.template_id:
        return Decimal(0)
    total = Transaction.objects.filter(
        upload__template_id=account.template_id, period=period, currency_id=account.currency_id, parent__isnull=True
    ).aggregate(total=Sum(F("amount") * F("account__sign")))["total"]
    return total or Decimal(0)


def savings_status(period) -> dict:
    """Every active account's opening, movements, calculated and real balance, with totals in local currency.

    `total` is the cash on hand: the real balance where typed, else the calculated one.
    """
    accounts = list(SavingsAccount.objects.filter(active=True).select_related("currency", "template"))
    balances = {b.account_id: b for b in SavingsBalance.objects.filter(period=period)}
    rows, total, total_calculated = [], Decimal(0), Decimal(0)
    for account in accounts:
        balance = balances.get(account.id)
        opening = balance.opening if balance else Decimal(0)
        real = balance.real if balance else None
        moved = movements(account, period)
        calculated = opening + moved
        rate = latest_rate(account.currency)
        total_calculated += calculated * rate
        total += (calculated if real is None else real) * rate
        rows.append(
            {
                "account": account.id,
                "account_name": account.name,
                "currency": account.currency.alpha3,
                "template": account.template_id,
                "template_name": account.template.name if account.template else None,
                "opening": opening,
                "movements": moved,
                "calculated": calculated,
                "real": real,
                "difference": None if real is None else real - calculated,
            }
        )
    return {
        "period": period.id,
        "total": total.quantize(Decimal("0.01")),
        "total_calculated": total_calculated.quantize(Decimal("0.01")),
        "accounts": rows,
        "missing_rates": missing_rates(accounts),
    }
