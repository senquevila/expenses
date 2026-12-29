from django.db import migrations

# reverse recreates the view from 0008 so unapplying past it still works
CREATE = """
CREATE MATERIALIZED VIEW expenses_account_usage AS
SELECT a.id AS account_id,
       COUNT(t.id) AS usage,
       ROW_NUMBER() OVER (ORDER BY COUNT(t.id) DESC, a.name) AS position
FROM expenses_account a
LEFT JOIN expenses_transaction t ON t.account_id = a.id
GROUP BY a.id;
CREATE UNIQUE INDEX expenses_account_usage_pk ON expenses_account_usage (account_id);
"""


class Migration(migrations.Migration):
    dependencies = [
        ("expenses", "0014_account_icon"),
    ]

    operations = [
        migrations.DeleteModel(name="AccountUsage"),
        migrations.RunSQL(
            "DROP MATERIALIZED VIEW IF EXISTS expenses_account_usage;",
            reverse_sql=CREATE,
        ),
    ]
