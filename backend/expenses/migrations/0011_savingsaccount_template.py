import django.db.models.deletion
from django.db import migrations, models


def identifier_to_template(apps, schema_editor):
    """Each account gets the template its identifier's uploads used, or the template named like the identifier."""
    SavingsAccount = apps.get_model("expenses", "SavingsAccount")
    Upload = apps.get_model("expenses", "Upload")
    UploadTemplate = apps.get_model("expenses", "UploadTemplate")
    for account in SavingsAccount.objects.exclude(identifier__isnull=True).exclude(identifier=""):
        template_id = (
            Upload.objects.filter(identifier=account.identifier, template__isnull=False)
            .order_by("-created")
            .values_list("template_id", flat=True)
            .first()
        ) or UploadTemplate.objects.filter(name=account.identifier).values_list("id", flat=True).first()
        if template_id:
            account.template_id = template_id
            account.save(update_fields=["template"])


def uploads_identifier_from_template(apps, schema_editor):
    """Uploads with a template take its name as identifier, so both always match."""
    Upload = apps.get_model("expenses", "Upload")
    for upload in Upload.objects.filter(template__isnull=False).select_related("template"):
        if upload.identifier != upload.template.name:
            upload.identifier = upload.template.name
            upload.save(update_fields=["identifier"])


def template_to_identifier(apps, schema_editor):
    SavingsAccount = apps.get_model("expenses", "SavingsAccount")
    for account in SavingsAccount.objects.filter(template__isnull=False).select_related("template"):
        account.identifier = account.template.name
        account.save(update_fields=["identifier"])


class Migration(migrations.Migration):
    dependencies = [
        ("expenses", "0010_savings"),
    ]

    operations = [
        migrations.AddField(
            model_name="savingsaccount",
            name="template",
            field=models.ForeignKey(
                blank=True,
                limit_choices_to={"upload_type": "SAVINGS_ACCOUNT"},
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="expenses.uploadtemplate",
                verbose_name="Plantilla",
            ),
        ),
        migrations.RunPython(identifier_to_template, template_to_identifier),
        migrations.RunPython(uploads_identifier_from_template, migrations.RunPython.noop),
        migrations.RemoveField(model_name="savingsaccount", name="identifier"),
    ]
