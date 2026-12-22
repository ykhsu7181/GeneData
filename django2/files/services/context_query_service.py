"""Project-authorized Context catalog reads; no anonymous Context directory."""

from dataclasses import dataclass

from django.db import transaction

from files.models import ContextEntity
from files.services.core_audit_service import compute_core_audit_digest
from files.services.core_content_snapshot import context_content_snapshot
from files.services.data_asset_access_service import (
    filter_visible_contexts, resolve_context_access,
)
from files.services.data_asset_lifecycle_policy import (
    CONTEXT_TRANSITIONS, LifecyclePolicyError, resolve_context_transition,
)
from files.services.project_query_service import (
    ProjectQueryError, get_project_detail,
)
from files.services.project_service import get_project_role, lock_project_for_core_write


class ContextQueryError(ValueError):
    pass


class ContextQueryNotFound(ContextQueryError):
    pass


@dataclass(frozen=True)
class ContextQueryPage:
    items: tuple
    total: int
    limit: int
    offset: int


def query_contexts(
    *, project_code, user=None, context_type_key="", profile_key="", status="",
    context_code="", limit=50, offset=0,
):
    try:
        project = get_project_detail(project_code=project_code, user=user)
    except ProjectQueryError as exc:
        raise ContextQueryNotFound("Project is unavailable.") from exc
    if (
        type(limit) is not int or not 1 <= limit <= 200
        or type(offset) is not int or offset < 0
    ):
        raise ContextQueryError("Invalid pagination.")
    rows = filter_visible_contexts(
        ContextEntity.objects.select_related("project").filter(project=project), user=user
    )
    for field, value in (
        ("context_type_key", context_type_key), ("profile_key", profile_key),
        ("status", status), ("context_code", context_code),
    ):
        if value:
            rows = rows.filter(**{field: value})
    rows = rows.order_by("context_code")
    return ContextQueryPage(
        items=tuple(_list_item(row) for row in rows[offset:offset + limit]),
        total=rows.count(), limit=limit, offset=offset,
    )


def get_visible_context(*, context_code, user=None):
    context = filter_visible_contexts(
        ContextEntity.objects.select_related("project"), user=user
    ).filter(context_code=context_code).first()
    if context is None:
        raise ContextQueryNotFound("Context is unavailable.")
    return context


def available_context_actions(*, context, user=None):
    role = get_project_role(project=context.project, user=user)
    actions = []
    for action in CONTEXT_TRANSITIONS:
        try:
            resolve_context_transition(action, context.status, role)
        except LifecyclePolicyError:
            continue
        actions.append(action)
    return tuple(actions)


def get_context_detail(*, context_code, user=None):
    # Find an authorized owning Project before taking the same lock as writers.
    context = get_visible_context(context_code=context_code, user=user)
    with transaction.atomic():
        lock_project_for_core_write(context.project_id)
        # Membership may have changed while waiting for the Project lock.
        context = get_visible_context(context_code=context_code, user=user)
        return _project_context_detail(context, user=user)


def _project_context_detail(context, *, user):
    relations = []
    for relation in context.outgoing_context_relations.select_related(
        "target_context"
    ).order_by("relation_type", "target_context__context_code"):
        if resolve_context_access(relation.target_context, user=user).allowed:
            relations.append({
                "target_context_code": relation.target_context.context_code,
                "relation_type": relation.relation_type,
            })
    return {
        **_list_item(context),
        "schema_version": context.schema_version,
        "metadata": context.metadata,
        "relations": relations,
        "external_identifiers": tuple({
            "identifier_id": item.pk,
            "namespace_key": item.namespace_key,
            "display_value": item.display_value,
        } for item in context.external_identifiers.order_by("namespace_key", "pk")),
        "available_actions": available_context_actions(context=context, user=user),
        "content_digest": compute_core_audit_digest(context_content_snapshot(context)),
        "created_at": context.created_at,
    }


def _list_item(context):
    return {
        "context_code": context.context_code, "name": context.name,
        "project_code": context.project.project_code,
        "context_type_key": context.context_type_key, "profile_key": context.profile_key,
        "status": context.status, "description": context.description,
        "updated_at": context.updated_at,
    }
