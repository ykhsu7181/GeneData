"""Active and independently retained file application routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .archive_views import ArchivedGenomeFileViewSet
from .codonw_views import CodonWViewSet
from .jbrowse_asset_api_views import browser_asset


urlpatterns = [
    path("browser-assets/<int:file_id>/", browser_asset, name="jbrowse-browser-asset"),
    path(
        "download-transcriptome/",
        ArchivedGenomeFileViewSet.as_view({"get": "download_transcriptome"}),
        name="genomefile-archive-download-transcriptome",
    ),
    path(
        "transcriptome-types/",
        ArchivedGenomeFileViewSet.as_view({"get": "transcriptome_types"}),
        name="genomefile-archive-transcriptome-types",
    ),
    path(
        "files/",
        ArchivedGenomeFileViewSet.as_view({"get": "list"}),
        name="genomefile-archive-admin-files",
    ),
    path(
        "statistics/",
        ArchivedGenomeFileViewSet.as_view({"get": "list"}),
        name="genomefile-archive-admin-statistics",
    ),
    path(
        "rescan/",
        ArchivedGenomeFileViewSet.as_view({"post": "create"}),
        name="genomefile-archive-admin-rescan",
    ),
    path(
        "codonw/analysis/",
        CodonWViewSet.as_view({"post": "codonw_analysis"}),
        name="codonw-analysis",
    ),
    path(
        "codonw/status/<str:task_id>/",
        CodonWViewSet.as_view({"get": "codonw_status"}),
        name="codonw-status",
    ),
    path(
        "codonw/history/",
        CodonWViewSet.as_view({"get": "codonw_history"}),
        name="codonw-history",
    ),
    path(
        "codonw/download/<str:task_id>/",
        CodonWViewSet.as_view({"get": "codonw_download"}),
        name="codonw-download",
    ),
    path(
        "codonw/delete/<str:task_id>/",
        CodonWViewSet.as_view({"delete": "codonw_delete"}),
        name="codonw-delete",
    ),
    path(
        "codonw/results/<str:task_id>/",
        CodonWViewSet.as_view({"get": "codonw_results"}),
        name="codonw-results",
    ),
    path(
        "codonw/result-upload/",
        CodonWViewSet.as_view({"post": "codonw_result_upload"}),
        name="codonw-result-upload",
    ),
]


router = DefaultRouter()
router.register("genome-files", ArchivedGenomeFileViewSet, basename="genomefile-archive")
urlpatterns.append(path("", include(router.urls)))
