from collections import defaultdict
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
