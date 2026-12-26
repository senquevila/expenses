from django.conf import settings
from django.db import migrations

# Records the app needs to work on a fresh database: the default currency (HNL) and USD
# for forms and the dollar exchange, and the default accounts used by uploads.
CURRENCIES = [("HNL", "Lempira"), ("USD", "US Dollar")]
ACCOUNTS = [(settings.DEFAULT_EXPENSE_ACCOUNT, -1), (settings.DEFAULT_INCOME_ACCOUNT, 1)]  # Account.EXPENSE / INCOME


def seed(apps, schema_editor):
    Currency = apps.get_model("expenses", "Currency")
    Account = apps.get_model("expenses", "Account")
    for alpha3, name in CURRENCIES:
        if not Currency.objects.filter(alpha3=alpha3).exists():
            Currency.objects.create(alpha3=alpha3, name=name)
    for name, sign in ACCOUNTS:
        if not Account.objects.filter(name=name).exists():
            Account.objects.create(name=name, sign=sign)


class Migration(migrations.Migration):
    dependencies = [("expenses", "0004_email_verification")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
