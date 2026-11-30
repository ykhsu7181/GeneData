"""Authorized internal query projection for the ADR-005 new warehouse core."""

from dataclasses import dataclass

from files.models import AssetFileMembership, DataAsset
from files.services.data_asset_access_service import (
    filter_visible_asset_file_memberships,
    filter_visible_data_assets,
    project_context_for_asset,
    resolve_data_asset_file_access,
    resolve_data_asset_relation_access,
)
from files.services.data_asset_registry_service import load_data_asset_registry
from files.services.project_service import get_project_role


class DataAssetQueryError(ValueError):
    pass


@dataclass(frozen=True)
class DataAssetQueryPage:
    items: tuple
    total: int
    limit: int
    offset: int


def query_data_assets(
    *, user=None, asset_code="", project_code="", data_type_key="",
    profile_key="", context_code="", namespace_key="", external_value="",
    limit=50, offset=0, registry=None,
):
    """Filter authorization first, then filters and pagination, then project rows."""
    if not isinstance(limit, int) or limit < 1 or limit > 200:
        raise DataAssetQueryError("limit must be an integer between 1 and 200")
    if not isinstance(offset, int) or offset < 0:
        raise DataAssetQueryError("offset must be a non-negative integer")
    if bool(namespace_key) != bool(external_value):
        raise DataAssetQueryError(
            "namespace_key and external_value must be supplied together"
        )

    queryset = filter_visible_data_assets(
        DataAsset.objects.select_related("project", "created_by"), user=user
    )
    if asset_code:
        queryset = queryset.filter(asset_code=asset_code)
    if project_code:
        queryset = queryset.filter(project__project_code=project_code)
    if data_type_key:
        queryset = queryset.filter(data_type_key=data_type_key)
    if profile_key:
        queryset = queryset.filter(profile_key=profile_key)
    if context_code:
        queryset = queryset.filter(context_links__context__context_code=context_code)
    if namespace_key:
        registry = registry or load_data_asset_registry()
        namespace = registry.resolve_current_namespace(namespace_key)
        normalized = namespace.normalize(external_value)
        queryset = queryset.filter(
            external_identifiers__namespace_key=namespace.key,
            external_identifiers__normalized_value=normalized,
        )
    queryset = queryset.distinct().order_by("asset_code")
    total = queryset.count()
    assets = tuple(queryset[offset:offset + limit])
    registry = registry or load_data_asset_registry()
    return DataAssetQueryPage(
        items=tuple(_project_asset(asset, user=user, registry=registry) for asset in assets),
        total=total,
        limit=limit,
        offset=offset,
    )


def _project_asset(asset, *, user, registry):
    files = []
    memberships = filter_visible_asset_file_memberships(
        AssetFileMembership.objects.filter(asset=asset).select_related("data_file"),
        user=user,
    ).order_by("file_role", "position", "id")
    for membership in memberships:
        decision = resolve_data_asset_file_access(
            asset, membership.data_file, user=user
        )
        if not decision.allowed:
            continue
        files.append({
            "file_code": membership.data_file.file_code,
            "file_role": membership.file_role,
            "position": membership.position,
            "is_primary": membership.is_primary,
        })

    contexts = []
    for link in asset.context_links.select_related("context").order_by(
        "relation_type", "position", "context__context_code"
    ):
        projection = project_context_for_asset(asset, link.context, user=user)
        if not projection.allowed:
            continue
        contexts.append({
            "context_code": link.context.context_code,
            "context_type_key": link.context.context_type_key,
            "profile_key": link.context.profile_key,
            "relation_type": link.relation_type,
            "position": link.position,
            "metadata": projection.metadata,
            "full": projection.full,
        })

    relations = []
    relation_sets = (
        ("outgoing", asset.outgoing_asset_relations.select_related("source_asset", "target_asset")),
        ("incoming", asset.incoming_asset_relations.select_related("source_asset", "target_asset")),
    )
    for direction, queryset in relation_sets:
        for relation in queryset.order_by("relation_type", "id"):
            if not resolve_data_asset_relation_access(relation, user=user).allowed:
                continue
            other = relation.target_asset if direction == "outgoing" else relation.source_asset
            relations.append({
                "direction": direction,
                "relation_type": relation.relation_type,
                "asset_code": other.asset_code,
            })

    identifiers = tuple(
        {"namespace_key": item.namespace_key, "display_value": item.display_value}
        for item in asset.external_identifiers.order_by(
            "namespace_key", "normalized_value"
        )
    )
    metadata = dict(asset.metadata)
    if get_project_role(project=asset.project, user=user) is None:
        profile = registry.resolve_exact_asset_profile(
            asset.data_type_key,
            asset.profile_key,
            asset.schema_version,
            asset.schema_digest,
        )
        metadata = {
            key: metadata[key]
            for key in profile.public_metadata_fields
            if key in metadata
        }
    return {
        "asset_code": asset.asset_code,
        "name": asset.name,
        "project_code": asset.project.project_code,
        "data_type_key": asset.data_type_key,
        "profile_key": asset.profile_key,
        "schema_version": asset.schema_version,
        "version": asset.version,
        "status": asset.status,
        "visibility": asset.visibility,
        "metadata": metadata,
        "description": asset.description,
        "files": tuple(files),
        "contexts": tuple(contexts),
        "relations": tuple(relations),
        "external_identifiers": identifiers,
    }
