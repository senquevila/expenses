from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from expenses.models import Account, Currency, Period, Transaction


class TestTransactionListTotal(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.period = Period.objects.create(month=1, year=2026, closed=False)
        currency = Currency.objects.create(alpha3="HNL", name="Lempira")
        cls.food = Account.objects.create(name="Food", sign=Account.HABER)
        cls.rent = Account.objects.create(name="Rent", sign=Account.HABER)
        for account, amount in [(cls.food, "100.00"), (cls.food, "50.25"), (cls.rent, "900.00")]:
            Transaction.objects.create(period=cls.period, account=account, currency=currency, amount=Decimal(amount))

    def test_total_covers_filtered_queryset(self):
        url = reverse("api-expenses-list")
        self.assertEqual(Decimal(str(self.client.get(url).data["total"]["value"])), Decimal("1050.25"))
        filtered = self.client.get(url, {"account": self.food.pk}).data["total"]["value"]
        self.assertEqual(Decimal(str(filtered)), Decimal("150.25"))
