"""expenses_backend URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.http import Http404
from django.urls import include, path, re_path
from django.views.static import serve


# ponytail: Django serves the frontend files directly; put nginx/whitenoise in front if traffic grows
def frontend_view(request, path=""):
    root = Path(settings.FRONTEND_DIR)
    if (root / path).is_dir():
        path = f"{path.rstrip('/')}/index.html".lstrip("/")
    try:
        return serve(request, path, document_root=root)
    except Http404:
        response = serve(request, "404.html", document_root=root)
        response.status_code = 404
        return response


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/expenses/", include("expenses.api.urls")),
    path("__debug__/", include("debug_toolbar.urls")),
    # keep last. Backend prefixes are excluded so e.g. /admin falls through to
    # APPEND_SLASH (-> /admin/) instead of the frontend's 404 page (-> /login/)
    re_path(r"^(?!(?:admin|api|__debug__|static|media)(?:/|$))(?P<path>.*)$", frontend_view),
]
