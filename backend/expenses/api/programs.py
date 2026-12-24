import io
from pathlib import Path

from django.core.management import call_command, find_commands, load_command_class
from django.core.management.base import CommandError
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

import expenses

__all__ = ["programs_view", "run_program_view"]

# Every management command of the expenses app is a program: adding a command adds a button
COMMANDS_DIR = Path(expenses.__file__).parent / "management"


def _programs():
    return {name: load_command_class("expenses", name) for name in sorted(find_commands(COMMANDS_DIR))}


@api_view(["GET"])
@permission_classes([IsAdminUser])
def programs_view(request):
    return Response(
        [
            {"name": name, "help": command.help, "destructive": getattr(command, "destructive", False)}
            for name, command in _programs().items()
        ]
    )


@api_view(["POST"])
@permission_classes([IsAdminUser])
def run_program_view(request, name):
    if name not in _programs():  # never call_command with arbitrary (e.g. flush) names
        return Response({"detail": "Unknown program."}, status=404)
    out = io.StringIO()
    try:
        call_command(name, stdout=out, stderr=out)
    except CommandError as e:
        return Response({"detail": str(e), "output": out.getvalue()}, status=400)
    return Response({"output": out.getvalue().strip()})
