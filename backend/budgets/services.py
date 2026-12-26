import calendar
from collections import defaultdict
from datetime import date
from decimal import Decimal
from statistics import median

from django.db import transaction
from django.db.models import Q, Sum

from budgets.models import Budget, BudgetAssignment
from expenses.models import Account, Period, Transaction

HISTORY_MONTHS = 3
CENTS = Decimal("0.01")


def history_periods(period: Period) -> list[Period]:
    """The last HISTORY_MONTHS closed periods before `period`."""
    return list(
        Period.objects.filter(active=True, closed=True)
        .filter(Q(year__lt=period.year) | Q(year=period.year, month__lt=period.month))
        .order_by("-year", "-month")[:HISTORY_MONTHS]
    )


def suggest_amounts(period: Period) -> dict[int, Decimal]:
    """Per valid expense account: median monthly spend over the history periods it appears in."""
    rows = (
        Transaction.objects.valid()
        .filter(period__in=history_periods(period), account__sign=Account.EXPENSE)
        .values("period_id", "account_id")
        .annotate(total=Sum("local_amount"))
    )
    spend_by_account = defaultdict(list)
    for row in rows:
        spend_by_account[row["account_id"]].append(-row["total"])  # expenses are stored negative
    suggested = {account_id: Decimal(median(months)).quantize(CENTS) for account_id, months in spend_by_account.items()}
    return {account_id: amount for account_id, amount in suggested.items() if amount > 0}  # drop net refunds


@transaction.atomic
def generate_budget(period: Period) -> Budget:
    """Create the period's budget, or regenerate it: manual edits to its amounts are replaced."""
    budget, _ = Budget.objects.get_or_create(period=period)
    budget.budgetassignment_set.all().delete()
    BudgetAssignment.objects.bulk_create(
        BudgetAssignment(budget=budget, account_id=account_id, amount=amount)
        for account_id, amount in suggest_amounts(period).items()
    )
    return budget


def budget_status(budget: Budget, today: date) -> dict:
    """Budget vs actual spend per account, with a month-end projection at the current daily pace.

    Accounts with spend but no assignment show up with budget 0, so they always count as over budget.
    """
    period = budget.period
    days_in_month = calendar.monthrange(period.year, period.month)[1]
    if (today.year, today.month) < (period.year, period.month):
        days_elapsed = 0
    elif (today.year, today.month) == (period.year, period.month):
        days_elapsed = today.day
    else:
        days_elapsed = days_in_month

    names = {}
    budgeted = {}
    for account_id, name, amount in budget.budgetassignment_set.values_list("account_id", "account__name", "amount"):
        names[account_id] = name
        budgeted[account_id] = amount
    spent = {}
    rows = (
        Transaction.objects.valid()
        .filter(period=period, account__sign=Account.EXPENSE)
        .values_list("account_id", "account__name")
        .annotate(total=Sum("local_amount"))
    )
    for account_id, name, total in rows:
        names[account_id] = name
        spent[account_id] = max(-total, Decimal(0))  # expenses are stored negative; a net refund counts as 0

    def projected(amount: Decimal) -> Decimal:
        # ponytail: linear pace, front-loaded months (rent on day 1) over-project early in the month
        return (amount / days_elapsed * days_in_month).quantize(CENTS) if days_elapsed else amount

    def line(amount: Decimal, used: Decimal) -> dict:
        projection = projected(used)
        return {
            "budget": amount,
            "spent": used,
            "percentage": float(used / amount * 100) if amount else None,
            "projected": projection,
            "over_budget": projection > amount,
        }

    accounts = sorted(
        (
            {"account": account_id, "account_name": names[account_id]}
            | line(budgeted.get(account_id, Decimal(0)), spent.get(account_id, Decimal(0)))
            for account_id in names
        ),
        key=lambda a: a["spent"],
        reverse=True,
    )
    return {
        "period": period.id,
        "days_elapsed": days_elapsed,
        "days_in_month": days_in_month,
        **line(sum(budgeted.values(), Decimal(0)), sum(spent.values(), Decimal(0))),
        "accounts": accounts,
    }
