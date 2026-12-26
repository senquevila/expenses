from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from budgets.models import Budget
from budgets.services import generate_budget, suggest_amounts
from expenses.models import Account, Currency, Period, Transaction
from expenses.tests import AuthTestCase


class BudgetFixture(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.currency = Currency.objects.get(alpha3="HNL")
        cls.food = Account.objects.create(name="Food", sign=Account.EXPENSE)
        cls.fuel = Account.objects.create(name="Fuel", sign=Account.EXPENSE)
        cls.salary = Account.objects.create(name="Salary", sign=Account.INCOME)
        cls.card_payment = Account.objects.create(name="Card payment", sign=Account.EXPENSE, is_valid=False)
        # Aug..Nov 2026 closed, Dec 2026 open, Jan 2027 is the period to budget
        cls.old, cls.sep, cls.oct, cls.nov = (
            Period.objects.create(year=2026, month=m, closed=True) for m in (8, 9, 10, 11)
        )
        cls.open_dec = Period.objects.create(year=2026, month=12, closed=False)
        cls.target = Period.objects.create(year=2027, month=1)

    def spend(self, period, account, amount):
        Transaction.objects.create(period=period, account=account, currency=self.currency, amount=Decimal(amount))


class TestSuggestAmounts(BudgetFixture):
    def test_median_of_last_three_closed_periods(self):
        self.spend(self.old, self.food, "9999")  # 4th closed period back: ignored
        self.spend(self.sep, self.food, "100")
        self.spend(self.oct, self.food, "300")
        self.spend(self.oct, self.food, "100")  # same month adds up: 400
        self.spend(self.nov, self.food, "200")
        self.spend(self.open_dec, self.food, "5000")  # open period: ignored
        self.assertEqual(suggest_amounts(self.target), {self.food.id: Decimal("200.00")})

    def test_uses_only_months_the_account_appears_in(self):
        self.spend(self.oct, self.fuel, "100.01")
        self.spend(self.nov, self.fuel, "100.02")
        self.assertEqual(suggest_amounts(self.target), {self.fuel.id: Decimal("100.02")})  # 100.015 rounded

    def test_skips_income_invalid_accounts_and_net_refunds(self):
        self.spend(self.nov, self.salary, "3000")
        self.spend(self.nov, self.card_payment, "800")
        self.spend(self.nov, self.fuel, "-50")  # refund bigger than spend
        self.assertEqual(suggest_amounts(self.target), {})

    def test_regenerate_replaces_assignments(self):
        self.spend(self.nov, self.food, "200")
        budget = generate_budget(self.target)
        budget.budgetassignment_set.update(amount=1)  # manual edit
        self.spend(self.nov, self.fuel, "50")
        budget = generate_budget(self.target)
        amounts = dict(budget.budgetassignment_set.values_list("account__name", "amount"))
        self.assertEqual(amounts, {"Food": Decimal("200.00"), "Fuel": Decimal("50.00")})
        self.assertEqual(budget.total, Decimal("250.00"))
        self.assertEqual(Budget.objects.count(), 1)


class TestGenerateEndpoint(AuthTestCase, BudgetFixture):
    def test_generate_returns_budget(self):
        self.spend(self.nov, self.food, "200")
        response = self.client.post(reverse("api-budgets-generate"), {"period": self.target.id})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["period"], self.target.id)
        self.assertEqual(response.data["total"]["value"], Decimal("200.00"))
        self.assertEqual([a["account_name"] for a in response.data["assignments"]], ["Food"])

    def test_unknown_period_is_rejected(self):
        response = self.client.post(reverse("api-budgets-generate"), {"period": 0})
        self.assertEqual(response.status_code, 400)
