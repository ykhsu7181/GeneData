"""filemanager URL Configuration."""

from django.contrib import admin
from django.conf import settings
from django.http import JsonResponse
from django.urls import include, path

def debug_view(request):
    """Debug view to test if Django is receiving requests."""
    return JsonResponse(
        {
            "status": "Django is working",
            "path": request.path,
            "method": request.method,
        }
    )


def debug_urlpatterns():
    if not settings.DEBUG:
        return []
    return [path("gd/api/debug/", debug_view, name="debug")]


urlpatterns = [
    path("admin/", admin.site.urls),
    path("gd/api/catalog/", include("files.catalog_api.urls")),
    path("gd/api/files/", include("files.urls")),
    path("gd/api/integrations/", include("integrations.urls")),
    path("api/files/", include("files.urls")),
    path("api-auth/", include("rest_framework.urls")),
]

urlpatterns += debug_urlpatterns()
