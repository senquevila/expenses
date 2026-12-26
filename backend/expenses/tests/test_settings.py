from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from expenses.models import Account, Currency, Period, ProgramTransaction, Transaction


class TestAccountSettings(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ana", password="old-pass-123")
        self.client.force_login(self.user)

    def test_change_username(self):
        response = self.client.patch(reverse("api-auth-me"), {"username": "ana2"}, content_type="application/json")
        self.assertEqual(response.json()["username"], "ana2")
        User.objects.create_user("taken")
        response = self.client.patch(reverse("api-auth-me"), {"username": "taken"}, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_change_password(self):
        def change(current, new):
            data = {"current_password": current, "new_password": new}
            return self.client.post(reverse("api-auth-password"), data).status_code

        self.assertEqual(change("nope", "N3w-pass-xyz"), 400)
        self.assertEqual(change("old-pass-123", "123"), 400)  # fails password validators
        self.assertEqual(change("old-pass-123", "N3w-pass-xyz"), 204)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("N3w-pass-xyz"))


class TestBackup(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="x", is_staff=True)
        self.client.force_login(self.admin)
        currency = Currency.objects.get(alpha3="HNL")
        account = Account.objects.create(name="Food", sign=Account.INCOME)
        ProgramTransaction.objects.create(account=account, currency=currency, amount=10, name="Rent", end_date=None)
        Period.objects.create(month=1, year=2026)

    def test_roundtrip_restores_exact_data(self):
        tx_count = Transaction.objects.count()
        backup = self.client.get(reverse("api-backup")).content
        Account.objects.create(name="Added later", sign=Account.INCOME)
        Period.objects.all().delete()

        response = self.client.post(reverse("api-backup"), {"file": SimpleUploadedFile("b.json", backup)})
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Account.objects.filter(name="Added later").exists())
        self.assertTrue(Account.objects.filter(name="Food").exists())
        self.assertEqual(Period.objects.count(), 1)
        self.assertEqual(Transaction.objects.count(), tx_count)  # signal skipped on raw load
        Account.objects.create(name="New", sign=Account.INCOME)  # sequences reset -> no pk clash

    def test_bad_file_keeps_data(self):
        response = self.client.post(reverse("api-backup"), {"file": SimpleUploadedFile("b.json", b"not json")})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Account.objects.filter(name="Food").exists())

    def test_non_staff_forbidden(self):
        self.client.force_login(User.objects.create_user("bob", password="x"))
        self.assertEqual(self.client.get(reverse("api-backup")).status_code, 403)
