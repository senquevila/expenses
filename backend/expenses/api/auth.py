from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view
from rest_framework.response import Response

__all__ = ["logout_view"]


@api_view(["POST"])
def logout_view(request):
    """Revoke the user's token so it stops working server-side."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)
