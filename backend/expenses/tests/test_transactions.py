from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from expenses.models import Account, AccountUsage, Currency, Period, Transaction
from expenses.tests import AuthTestCase


class TestTransactionListTotal(AuthTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.period = Period.objects.create(month=1, year=2026, closed=False)
        currency = Currency.objects.get(alpha3="HNL")
        cls.food = Account.objects.create(name="Food", sign=Account.INCOME)
        cls.rent = Account.objects.create(name="Rent", sign=Account.INCOME)
        card = Account.objects.create(name="Card payment", sign=Account.INCOME, is_valid=False)
        for account, amount in [(cls.food, "100.00"), (cls.food, "50.25"), (cls.rent, "900.00"), (card, "5000.00")]:
            Transaction.objects.create(period=cls.period, account=account, currency=currency, amount=Decimal(amount))

    def test_total_covers_filtered_queryset(self):
        url = reverse("api-expenses-list")
        self.assertEqual(self.client.get(url).data["count"], 3)  # invalid account left out
        self.assertEqual(Decimal(str(self.client.get(url).data["total"]["value"])), Decimal("1050.25"))
        filtered = self.client.get(url, {"account": self.food.pk}).data["total"]["value"]
        self.assertEqual(Decimal(str(filtered)), Decimal("150.25"))

    def test_invalid_account_transaction_still_editable(self):
        tx = Transaction.objects.filter(account__is_valid=False).first()
        url = reverse("api-expenses-detail", args=[tx.pk])
        response = self.client.patch(url, {"account": self.food.pk}, content_type="application/json")
        self.assertEqual(response.status_code, 200)

    def test_closed_period_rejects_create_and_edit(self):
        closed = Period.objects.create(month=2, year=2026, closed=True)
        currency = Currency.objects.get(alpha3="HNL")
        payload = {"period": closed.pk, "account": self.food.pk, "currency": currency.pk, "amount": "1.00"}
        response = self.client.post(reverse("api-expenses-list"), payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("closed", response.data["period"][0])
        tx = Transaction.objects.create(period=closed, account=self.food, currency=currency, amount=Decimal("1"))
        url = reverse("api-expenses-detail", args=[tx.pk])
        response = self.client.patch(url, {"amount": "2.00"}, content_type="application/json")  # no "period" sent
        self.assertEqual(response.status_code, 400)
        self.assertIn("closed", response.data["period"][0])

    def test_create_returns_expanded_read_shape(self):
        currency = Currency.objects.get(alpha3="HNL")
        payload = {
            "period": self.period.pk,
            "account": self.food.pk,
            "currency": currency.pk,
            "amount": "12.50",
            "payment_date": "2026-01-15",
        }
        data = self.client.post(reverse("api-expenses-list"), payload).data
        self.assertEqual(data["account"]["id"], self.food.pk)
        self.assertEqual(data["period"]["id"], self.period.pk)
        self.assertEqual(Decimal(str(data["amount"]["value"])), Decimal("12.50"))
        self.assertIn("created", data)

    def test_accounts_ranked_by_usage_then_name(self):
        AccountUsage.refresh()
        results = self.client.get(reverse("api-accounts-list")).data["results"]
        rank = {a["name"]: a["usage_position"] for a in results}
        self.assertEqual([rank["Food"], rank["Card payment"], rank["Rent"]], [1, 2, 3])  # Card/Rent tie: by name


class TestAuth(TestCase):
    def test_api_requires_login_and_token_works(self):
        url = reverse("api-expenses-list")
        self.assertEqual(self.client.get(url).status_code, 401)
        User.objects.create_user("ana", password="secret123")
        token = self.client.post(reverse("api-auth-login"), {"username": "ana", "password": "secret123"}).data["token"]
        auth = {"HTTP_AUTHORIZATION": f"Token {token}"}
        self.assertEqual(self.client.get(url, **auth).status_code, 200)
        self.assertEqual(self.client.post(reverse("api-auth-logout"), **auth).status_code, 204)
        self.assertEqual(self.client.get(url, **auth).status_code, 401)


class TestBackendRoutesNotSwallowedByFrontend(TestCase):
    def test_admin_without_slash_redirects_to_admin(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/admin/")
        self.assertEqual(self.client.get("/api/expenses").status_code, 301)


class TestTransactionDateRange(AuthTestCase):
    def test_between_is_inclusive_and_validated(self):
        period = Period.objects.create(month=3, year=2026, closed=False)
        currency = Currency.objects.get(alpha3="HNL")
        account = Account.objects.create(name="Food", sign=Account.INCOME)
        for day in (1, 10, 20):
            Transaction.objects.create(
                period=period, account=account, currency=currency, amount=Decimal("1"), payment_date=date(2026, 3, day)
            )
        url = reverse("api-expenses-list")
        self.assertEqual(self.client.get(url, {"date_from": "2026-03-10", "date_to": "2026-03-20"}).data["count"], 2)
        self.assertEqual(self.client.get(url, {"date_to": "2026-03-01"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"date_from": "bad"}).status_code, 400)


class TestSplitTransaction(AuthTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.period = Period.objects.create(month=3, year=2026, closed=False)
        cls.currency = Currency.objects.get(alpha3="HNL")
        cls.food = Account.objects.create(name="Food", sign=Account.INCOME)
        cls.rent = Account.objects.create(name="Rent", sign=Account.INCOME)

    def setUp(self):
        super().setUp()
        self.parent = Transaction.objects.create(
            period=self.period, account=self.food, currency=self.currency, amount=Decimal("1000"), description="Bank"
        )
        self.url = reverse("api-expenses-split", args=[self.parent.pk])

    def test_split_creates_parts_and_hides_parent(self):
        parts = [{"account": self.food.pk, "amount": "300"}, {"account": self.rent.pk, "amount": "700"}]
        response = self.client.post(self.url, {"parts": parts}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        children = self.parent.children.all()
        self.assertEqual(children.count(), 2)
        self.assertTrue(all(c.description == "Bank" and c.period_id == self.period.pk for c in children))
        listed = self.client.get(reverse("api-expenses-list")).data
        self.assertEqual(listed["count"], 1)  # the parent row, parts nested inside it
        self.assertEqual(listed["results"][0]["id"], self.parent.pk)
        self.assertEqual(len(listed["results"][0]["children"]), 2)
        self.assertEqual(Decimal(str(listed["total"]["value"])), Decimal("1000"))  # parts counted, parent not

        # filtering by a part's account still finds the parent, and the total counts only that part
        by_rent = self.client.get(reverse("api-expenses-list"), {"account": self.rent.pk}).data
        self.assertEqual([r["id"] for r in by_rent["results"]], [self.parent.pk])
        self.assertEqual(Decimal(str(by_rent["total"]["value"])), Decimal("700"))

    def test_parts_must_add_up(self):
        parts = [{"account": self.food.pk, "amount": "300"}, {"account": self.rent.pk, "amount": "600"}]
        response = self.client.post(self.url, {"parts": parts}, content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.parent.children.exists())
