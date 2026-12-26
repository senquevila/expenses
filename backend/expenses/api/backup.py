import io
import tempfile

from django.apps import apps
from django.core.management import call_command
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from expenses.models import AccountUsage

__all__ = ["backup_view"]

BACKUP_APPS = ["expenses", "budgets"]  # users/tokens excluded: restoring never logs anyone out
# EmailVerification: tied to users, which aren't backed up. AccountUsage: a view, rebuilt after restore
EXCLUDED = ["expenses.EmailVerification", "expenses.AccountUsage"]


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def backup_view(request):
    """GET downloads a JSON backup; POST (multipart `file`) replaces all data with it."""
    if request.method == "GET":
        out = io.StringIO()
        call_command("dumpdata", *BACKUP_APPS, exclude=EXCLUDED, natural_foreign=True, indent=2, stdout=out)
        response = HttpResponse(out.getvalue(), content_type="application/json")
        name = f"expenses-backup-{timezone.localdate():%Y%m%d}.json"
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        return response

    upload = request.FILES.get("file")
    if not upload:
        return Response({"file": ["No file uploaded."]}, status=400)
    # loaddata needs a path, and it resets the Postgres sequences for us
    with tempfile.NamedTemporaryFile(suffix=".json") as tmp:
        for chunk in upload.chunks():
            tmp.write(chunk)
        tmp.flush()
        try:
            with transaction.atomic():  # bad file -> nothing deleted
                for label in BACKUP_APPS:
                    # reversed definition order deletes dependents (Loan -> Currency PROTECT) first
                    for model in reversed(list(apps.get_app_config(label).get_models())):
                        if model._meta.label not in EXCLUDED:
                            model.objects.all().delete()
                call_command("loaddata", tmp.name, verbosity=0)
                AccountUsage.refresh()
        except Exception as e:  # malformed JSON, unknown model, broken FK...
            return Response({"file": [f"Invalid backup: {e}"]}, status=400)
    return Response(status=204)
