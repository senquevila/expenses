from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from expenses.models import Account, Currency, Period, Transaction
from expenses.utils.tools import parse_exchange


class TestPrograms(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("admin", is_staff=True))

    def run_program(self, name):
        return self.client.post(reverse("api-program-run", kwargs={"name": name}))

    def test_lists_every_command_with_flags(self):
        programs = {p["name"]: p for p in self.client.get(reverse("api-programs")).json()}
        for name in ["fetch_dollar_rate", "apply_associations", "remove_invalid_transactions", "refresh_period_total"]:
            self.assertIn(name, programs)
        self.assertTrue(programs["remove_invalid_transactions"]["destructive"])
        self.assertFalse(programs["fetch_dollar_rate"]["destructive"])

    def test_runs_and_returns_output(self):
        invalid = Account.objects.create(name="__Invalido__", sign=Account.DEBE)
        Transaction.objects.create(
            period=Period.objects.create(month=1, year=2026),
            account=invalid,
            currency=Currency.objects.get(alpha3="HNL"),
            amount=10,
            description="x",
            payment_date=date(2026, 1, 1),
        )
        response = self.run_program("remove_invalid_transactions")
        self.assertEqual(response.json()["output"], "Removed 1 invalid transactions")
        self.assertFalse(Transaction.objects.exists())

    @override_settings(SCRAPING_URL="http://127.0.0.1:9/unreachable")
    def test_failure_is_reported(self):
        response = self.run_program("fetch_dollar_rate")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Problem capturing exchange", response.json()["detail"])

    def test_unknown_and_builtin_commands_are_rejected(self):
        self.assertEqual(self.run_program("flush").status_code, 404)

    def test_staff_only(self):
        self.client.force_login(User.objects.create_user("bob"))
        self.assertEqual(self.client.get(reverse("api-programs")).status_code, 403)
        self.assertEqual(self.run_program("apply_associations").status_code, 403)


class TestParseExchange(TestCase):
    BANK_PAGE = '<span>Venta</span> L <strong id="vusd">26.9761</strong> <strong id="cusd">26.8419</strong>'

    @override_settings(SCRAPING_TAG_ID="vusd")
    def test_reads_element_by_id(self):
        self.assertEqual(str(parse_exchange(self.BANK_PAGE)), "26.9761")

    @override_settings(SCRAPING_TAG_ID="missing")
    def test_missing_element_raises(self):
        with self.assertRaises(ValueError):
            parse_exchange(self.BANK_PAGE)

    @override_settings(SCRAPING_TAG_ID="")
    def test_text_fallback(self):
        self.assertEqual(str(parse_exchange("<p>Venta: LPS.24.6150</p>")), "24.6150")
