from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from expenses.models import Currency, CurrencyConvert, Subscription


class TestSubscriptionSummary(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("ana"))
        self.usd = Currency.objects.get(alpha3="USD")
        Subscription.objects.create(name="Anthropic", monthly_payment=20, currency=self.usd, is_active=True)

    def summary(self):
        return self.client.get(reverse("api-subscriptions-summary")).json()

    def test_warns_when_usd_has_no_rate(self):
        self.assertEqual(self.summary()["missing_rates"], ["USD"])

    def test_converts_usd_to_local_currency(self):
        CurrencyConvert.objects.create(currency=self.usd, exchange="26.9761")
        data = self.summary()
        self.assertEqual(data["missing_rates"], [])
        self.assertEqual(round(float(data["total"]["value"]), 2), 539.52)
        self.assertEqual(data["total"]["currency"], "HNL")
