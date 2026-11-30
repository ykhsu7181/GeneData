"""HTTP delivery for DataAsset-backed JBrowse files."""

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from files.services.data_asset_access_service import build_data_asset_file_response
from files.services.jbrowse_asset_service import (
    JBrowseAssetError,
    resolve_jbrowse_browser_file,
)


@api_view(["GET", "HEAD"])
@permission_classes([AllowAny])
def browser_asset(request, file_id):
    asset_code = request.query_params.get("asset_code") or ""
    if not asset_code:
        return _not_found()
    try:
        asset, data_file = resolve_jbrowse_browser_file(
            asset_code,
            file_id,
            user=request.user,
            roots=_jbrowse_protected_roots(),
        )
    except JBrowseAssetError:
        return _not_found()
    decision, response = build_data_asset_file_response(
        asset,
        data_file,
        user=request.user,
        roots=_jbrowse_protected_roots(),
        disposition="inline",
    )
    if not decision.allowed or response is None:
        return _not_found()
    return response


def _jbrowse_protected_roots():
    return {
        "manual": {
            "path": settings.MANUAL_FILES_DIR,
            "internal_uri": getattr(
                settings,
                "GENEDATA_JBROWSE_MANUAL_INTERNAL_PREFIX",
                "/_protected_manual_files/",
            ),
        },
        "derived": {
            "path": settings.GENEDATA_DERIVED_DATA_DIR,
            "internal_uri": getattr(
                settings,
                "GENEDATA_JBROWSE_DERIVED_INTERNAL_PREFIX",
                "/_protected_derived_data/",
            ),
        },
    }


def _not_found():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
