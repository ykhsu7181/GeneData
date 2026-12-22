"""Authorized read boundary for the ADR-005 DataAsset catalog API."""

from dataclasses import dataclass

from django.db.models import OuterRef, Q, Subquery

from files.models import AssetFileMembership, CoreAuditEvent, DataAsset, Project, ProjectMembership
from files.services.core_audit_service import compute_core_audit_digest
from files.services.core_content_snapshot import asset_content_snapshot
from files.services.data_asset_access_service import (
    filter_visible_asset_file_memberships,
    filter_visible_data_assets,
    project_context_for_asset,
    resolve_data_asset_file_access,
    resolve_data_asset_relation_access,
)
from files.services.data_asset_lifecycle_policy import (
    DATA_ASSET_TRANSITIONS,
    LifecyclePolicyError,
    resolve_data_asset_transition,
)
from files.services.data_asset_registry_service import (
    DataAssetRegistryError,
    load_data_asset_registry,
)
from files.services.project_service import get_project_role


class DataAssetQueryError(ValueError):
    pass


class DataAssetQueryNotFound(DataAssetQueryError):
    pass


class DataAssetReviewPermissionDenied(DataAssetQueryError):
    pass


@dataclass(frozen=True)
class DataAssetQueryPage:
    items: tuple
    total: int
    limit: int
    offset: int


def query_data_assets(
    *, user=None, q="", asset_code="", project_code="", data_type_key="",
    profile_key="", status="", visibility="", context_code="",
    namespace_key="", external_value="", limit=50, offset=0, registry=None,
):
    """Authorize rows before filtering, counting, pagination, and projection."""
    _validate_page(limit, offset)
    if bool(namespace_key) != bool(external_value):
        raise DataAssetQueryError(
            "namespace_key and external_value must be supplied together"
        )

    queryset = filter_visible_data_assets(
        DataAsset.objects.select_related("project", "created_by"), user=user
    )
    if q:
        queryset = queryset.filter(
            Q(asset_code__icontains=q)
            | Q(name__icontains=q)
            | Q(description__icontains=q)
        )
    if asset_code:
        queryset = queryset.filter(asset_code=asset_code)
    if project_code:
        queryset = queryset.filter(project__project_code=project_code)
    if data_type_key:
        queryset = queryset.filter(data_type_key=data_type_key)
    if profile_key:
        queryset = queryset.filter(profile_key=profile_key)
    if status:
        queryset = queryset.filter(status=status)
    if visibility:
        queryset = queryset.filter(visibility=visibility)
    if context_code:
        queryset = queryset.filter(context_links__context__context_code=context_code)
    if namespace_key:
        registry = registry or load_data_asset_registry()
        try:
            namespace = registry.resolve_current_namespace(namespace_key)
            normalized = namespace.normalize(external_value)
        except (DataAssetRegistryError, ValueError) as exc:
            raise DataAssetQueryError("Invalid external identifier filter") from exc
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


def query_review_assets(
    *, user, project_code="", status="", data_type_key="", limit=50, offset=0,
):
    """Read only the current review queue of Projects this user can review."""
    _validate_page(limit, offset)
    if status not in {"", DataAsset.STATUS_SUBMITTED, DataAsset.STATUS_APPROVED}:
        raise DataAssetQueryError("Invalid review status")
    user_id = _active_review_user_id(user)
    if user_id is None:
        raise DataAssetReviewPermissionDenied("Reviewer role is required")
    project_ids = ProjectMembership.objects.filter(
        user_id=user_id,
        role__in=(ProjectMembership.ROLE_OWNER, ProjectMembership.ROLE_MANAGER),
    ).values_list("project_id", flat=True)
    if project_code and not Project.objects.filter(
        pk__in=project_ids, project_code=project_code,
    ).exists():
        # A filtered Project outside the reviewer's scope is indistinguishable
        # from a Project that does not exist.
        raise DataAssetQueryNotFound("Review Project is unavailable")
    if not project_ids.exists():
        raise DataAssetReviewPermissionDenied("Reviewer role is required")

    submitted_event = CoreAuditEvent.objects.filter(
        asset_id=OuterRef("pk"), project_id=OuterRef("project_id"),
        event_type="asset_submitted",
    ).order_by("-created_at", "-pk").values("created_at")[:1]
    queryset = DataAsset.objects.filter(
        project_id__in=project_ids,
        status__in=(DataAsset.STATUS_SUBMITTED, DataAsset.STATUS_APPROVED),
    )
    if project_code:
        queryset = queryset.filter(project__project_code=project_code)
    if status:
        queryset = queryset.filter(status=status)
    if data_type_key:
        queryset = queryset.filter(data_type_key=data_type_key)
    queryset = queryset.annotate(submitted_at=Subquery(submitted_event)).order_by(
        "-submitted_at", "asset_code"
    )
    total = queryset.count()
    items = tuple({
        "asset_code": asset.asset_code,
        "name": asset.name,
        "project_code": asset.project.project_code,
        "data_type_key": asset.data_type_key,
        "profile_key": asset.profile_key,
        "status": asset.status,
        "submitted_at": asset.submitted_at,
        "updated_at": asset.updated_at,
    } for asset in queryset.select_related("project")[offset:offset + limit])
    return DataAssetQueryPage(items=items, total=total, limit=limit, offset=offset)


def _active_review_user_id(user):
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    if not getattr(user, "is_active", False):
        return None
    return getattr(user, "pk", None)


def get_data_asset_detail(*, asset_code, user=None, registry=None):
    """Return one authorized asset or the same not-found result for hidden rows."""
    asset = get_visible_data_asset(asset_code=asset_code, user=user)
    return _project_asset(
        asset, user=user, registry=registry or load_data_asset_registry()
    )


def get_visible_data_asset(*, asset_code, user=None):
    asset = (
        filter_visible_data_assets(
            DataAsset.objects.select_related("project", "created_by"), user=user
        )
        .filter(asset_code=asset_code)
        .first()
    )
    if asset is None:
        raise DataAssetQueryNotFound("DataAsset is unavailable")
    return asset


def available_data_asset_actions(*, asset, user=None):
    role = get_project_role(project=asset.project, user=user)
    if role is None:
        return ()
    actions = []
    for action in DATA_ASSET_TRANSITIONS:
        try:
            resolve_data_asset_transition(action, asset.status, role)
        except LifecyclePolicyError:
            continue
        if (
            action == "submit"
            and role == "contributor"
            and asset.created_by_id != getattr(user, "pk", None)
        ):
            continue
        actions.append(action)
    return tuple(actions)


def _project_asset(asset, *, user, registry):
    role = get_project_role(project=asset.project, user=user)
    full = role is not None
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
            "file_name": membership.data_file.file_name,
            "file_size": membership.data_file.file_size,
            "sha256": membership.data_file.sha256,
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
        ("outgoing", asset.outgoing_asset_relations.select_related(
            "source_asset", "target_asset"
        )),
        ("incoming", asset.incoming_asset_relations.select_related(
            "source_asset", "target_asset"
        )),
    )
    for direction, queryset in relation_sets:
        for relation in queryset.order_by("relation_type", "id"):
            if not resolve_data_asset_relation_access(relation, user=user).allowed:
                continue
            other = (
                relation.target_asset
                if direction == "outgoing"
                else relation.source_asset
            )
            relations.append({
                "direction": direction,
                "relation_type": relation.relation_type,
                "asset_code": other.asset_code,
            })

    identifiers = tuple(
        {
            **({"identifier_id": item.pk} if full else {}),
            "namespace_key": item.namespace_key,
            "display_value": item.display_value,
        }
        for item in asset.external_identifiers.order_by(
            "namespace_key", "normalized_value"
        )
    )
    metadata = dict(asset.metadata)
    if not full:
        try:
            profile = registry.resolve_exact_asset_profile(
                asset.data_type_key,
                asset.profile_key,
                asset.schema_version,
                asset.schema_digest,
            )
        except DataAssetRegistryError as exc:
            raise DataAssetQueryError("Asset profile contract is unavailable") from exc
        metadata = {
            key: metadata[key]
            for key in profile.public_metadata_fields
            if key in metadata
        }

    result = {
        "asset_code": asset.asset_code,
        "name": asset.name,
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
        "available_actions": available_data_asset_actions(asset=asset, user=user),
        "content_digest": compute_core_audit_digest(asset_content_snapshot(asset)),
        "created_at": asset.created_at,
        "updated_at": asset.updated_at,
        "published_at": asset.published_at,
    }
    if full:
        result["project_code"] = asset.project.project_code
    return result


def _validate_page(limit, offset):
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
        raise DataAssetQueryError("limit must be an integer between 1 and 200")
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        raise DataAssetQueryError("offset must be a non-negative integer")
