from decimal import Decimal

from django.urls import reverse

from expenses.models import (
    Account,
    Currency,
    CurrencyConvert,
    Period,
    SavingsAccount,
    SavingsBalance,
    Transaction,
    Upload,
    UploadTemplate,
)
from expenses.tests import AuthTestCase


class TestSavingsStatus(AuthTestCase):
    def test_opening_plus_upload_movements_and_local_total(self):
        hnl = Currency.objects.get(alpha3="HNL")
        usd = Currency.objects.get_or_create(alpha3="USD", defaults={"name": "Dólar"})[0]
        CurrencyConvert.objects.create(currency=usd, exchange=Decimal("25"))
        period = Period.objects.create(year=2026, month=12)
        other = Period.objects.create(year=2026, month=11)
        food = Account.objects.create(name="Food", sign=Account.EXPENSE)
        salary = Account.objects.create(name="Salary", sign=Account.INCOME)
        transfer = Account.objects.create(name="Own transfer", sign=Account.EXPENSE, is_valid=False)
        template = UploadTemplate.objects.create(name="BAC-123", upload_type=Upload.UploadType.SAVINGS_ACCOUNT)
        upload = Upload.objects.create(template=template)
        other_upload = Upload.objects.create(
            template=UploadTemplate.objects.create(name="CARD-9", upload_type="CREDIT_CARD")
        )
        for p, account, amount in [
            (period, salary, "500"),
            (period, food, "100"),
            (period, transfer, "50"),
            (other, food, "999"),
        ]:
            Transaction.objects.create(period=p, account=account, currency=hnl, amount=Decimal(amount), upload=upload)
        # another template's upload: ignored
        Transaction.objects.create(period=period, account=food, currency=hnl, amount=Decimal(777), upload=other_upload)

        bank = SavingsAccount.objects.create(name="Bank", currency=hnl, template=template)
        dollars = SavingsAccount.objects.create(name="Dollars", currency=usd)
        SavingsAccount.objects.create(name="Closed", currency=hnl, active=False)

        url = reverse("api-savings-accounts-set-balance", args=[bank.id])
        response = self.client.post(url, {"period": period.id, "opening": "1000"})
        self.assertEqual(response.status_code, 200)
        # a later partial update keeps the opening
        self.client.post(url, {"period": period.id, "real": "1300"})
        SavingsBalance.objects.create(account=dollars, period=period, opening=Decimal("10"))

        data = self.client.get(reverse("api-savings-accounts-status"), {"period": period.id}).json()
        rows = {
            r["account_name"]: (r["opening"], r["movements"], r["calculated"], r["real"], r["difference"])
            for r in data["accounts"]
        }
        # Bank: 1000 + 500 - 100 - 50 (invalid account still moves cash); Nov transaction ignored
        self.assertEqual(rows, {"Bank": (1000, 350, 1350, 1300, -50), "Dollars": (10, 0, 10, None, None)})
        self.assertEqual(data["total_calculated"], 1600)  # 1350 + 10 * 25
        self.assertEqual(data["total"], 1550)  # real where typed: 1300 + 10 * 25
