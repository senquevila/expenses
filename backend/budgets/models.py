from decimal import Decimal

from django.db import models
from django.utils.timezone import localdate


class Budget(models.Model):
    """Global like Period/Transaction: one budget per period."""

    period = models.OneToOneField("expenses.Period", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Presupuesto"
        verbose_name_plural = "Presupuestos"
        ordering = ["-period__year", "-period__month"]

    def __str__(self):
        return str(self.period)

    @property
    def is_active(self) -> bool:
        today = localdate()
        return (self.period.year, self.period.month) == (today.year, today.month)

    @property
    def total(self) -> Decimal:
        return self.budgetassignment_set.aggregate(total=models.Sum("amount"))["total"] or Decimal(0)


class BudgetAssignment(models.Model):
    """Planned spend for one account. Actual spend is computed from transactions, never stored."""

    budget = models.ForeignKey(Budget, on_delete=models.CASCADE)
    account = models.ForeignKey("expenses.Account", on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=13, decimal_places=2, default=0)

    class Meta:
        unique_together = ("budget", "account")
        verbose_name = "Asignacion de presupuesto"
        verbose_name_plural = "Asignaciones de presupuesto"

    def __str__(self):
        return f"{self.budget} => {self.account.name}: {self.amount}"
