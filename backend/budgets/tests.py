from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from budgets.models import Budget, BudgetAssignment
from budgets.services import budget_status, generate_budget, suggest_amounts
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

    def test_status_endpoint(self):
        self.spend(self.nov, self.food, "200")
        budget = generate_budget(self.target)
        response = self.client.get(reverse("api-budgets-status", kwargs={"pk": budget.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "HNL")
        self.assertEqual(response.data["budget"], Decimal("200.00"))


class TestBudgetStatus(BudgetFixture):
    def setUp(self):
        self.budget = Budget.objects.create(period=self.target)  # Jan 2027, 31 days
        BudgetAssignment.objects.create(budget=self.budget, account=self.food, amount=Decimal("310"))
        BudgetAssignment.objects.create(budget=self.budget, account=self.salary, amount=Decimal("0"))

    def by_name(self, data):
        return {a["account_name"]: a for a in data["accounts"]}

    def test_projects_at_current_pace(self):
        self.spend(self.target, self.food, "100")  # 100 in 10 days -> 310 by day 31
        food = self.by_name(budget_status(self.budget, date(2027, 1, 10)))["Food"]
        self.assertEqual((food["spent"], food["projected"]), (Decimal("100"), Decimal("310.00")))
        self.assertAlmostEqual(food["percentage"], 32.258, places=2)
        self.assertFalse(food["over_budget"])

        self.spend(self.target, self.food, "1")
        self.assertTrue(self.by_name(budget_status(self.budget, date(2027, 1, 10)))["Food"]["over_budget"])

    def test_unbudgeted_spend_is_over_budget(self):
        self.spend(self.target, self.fuel, "20")
        self.spend(self.target, self.card_payment, "500")  # invalid account: ignored
        data = budget_status(self.budget, date(2027, 1, 31))
        fuel = self.by_name(data)["Fuel"]
        self.assertEqual((fuel["budget"], fuel["percentage"], fuel["over_budget"]), (0, None, True))
        self.assertNotIn("Card payment", self.by_name(data))
        self.assertEqual((data["budget"], data["spent"]), (Decimal("310"), Decimal("20")))

    def test_past_and_future_periods(self):
        self.spend(self.target, self.food, "50")
        past = budget_status(self.budget, date(2027, 3, 1))
        self.assertEqual((past["days_elapsed"], past["projected"]), (31, Decimal("50.00")))
        future = budget_status(self.budget, date(2026, 12, 15))
        self.assertEqual((future["days_elapsed"], future["projected"]), (0, Decimal("50")))


class TestBudgetEndpoints(AuthTestCase, BudgetFixture):
    def setUp(self):
        super().setUp()
        self.budget = Budget.objects.create(period=self.target)

    def set_amount(self, account, amount):
        url = reverse("api-budgets-set-amount", kwargs={"pk": self.budget.pk})
        return self.client.post(url, {"account": account.id, "amount": amount})

    def test_set_amount_creates_then_updates(self):
        self.assertEqual(self.set_amount(self.food, "150.50").status_code, 200)
        response = self.set_amount(self.food, "90")
        self.assertEqual(response.data["budget"], Decimal("90.00"))
        self.assertEqual(self.budget.budgetassignment_set.get().amount, Decimal("90.00"))

    def test_set_amount_rejects_income_invalid_and_negative(self):
        self.assertEqual(self.set_amount(self.salary, "10").status_code, 400)
        self.assertEqual(self.set_amount(self.card_payment, "10").status_code, 400)
        self.assertEqual(self.set_amount(self.food, "-1").status_code, 400)

    def test_filter_by_period(self):
        response = self.client.get(reverse("api-budgets-list"), {"period": self.target.id})
        self.assertEqual([b["id"] for b in response.data["results"]], [self.budget.id])
        response = self.client.get(reverse("api-budgets-list"), {"period": self.nov.id})
        self.assertEqual(response.data["results"], [])
