from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from expenses.models import Currency, CurrencyConvert, Loan

TODAY = timezone.make_aware(timezone.datetime(2026, 12, 24))


@patch("django.utils.timezone.now", return_value=TODAY)
class TestLoanRemaining(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("ana"))
        self.usd = Currency.objects.get(alpha3="USD")
        # 12 months from 2026-06-01 -> ends 2027-06-01: 5 whole months left on 2026-12-24
        self.loan = Loan.objects.create(
            description="Car",
            amount=1200,
            currency=self.usd,
            start_date=date(2026, 6, 1),
            monthly_payment=100,
            months=12,
            bank="BAC",
        )

    def test_remaining_in_loan_currency(self, _now):
        data = self.client.get(reverse("api-loans-list")).json()["results"][0]
        self.assertEqual(data["remaining_months"], 5)
        self.assertEqual(Decimal(str(data["remaining"]["value"])), Decimal("500"))
        self.assertEqual(data["remaining"]["currency"], "USD")

    def test_summary_converts_remaining_to_local(self, _now):
        CurrencyConvert.objects.create(currency=self.usd, exchange="26")
        data = self.client.get(reverse("api-loans-summary")).json()
        self.assertEqual(Decimal(str(data["remaining"]["value"])), Decimal("13000"))

    def test_finished_loan_owes_nothing(self, _now):
        self.loan.start_date = date(2024, 1, 1)
        self.assertEqual(self.loan.remaining_months, 0)
        self.assertEqual(self.loan.remaining_amount, 0)
