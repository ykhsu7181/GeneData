"""Authorized read projections for Project catalog endpoints."""

from dataclasses import dataclass

from django.db.models import CharField, OuterRef, Subquery

from files.models import CoreAuditEvent, Project, ProjectMembership
from files.services.project_service import get_project_role


class ProjectQueryError(ValueError):
    pass


class ProjectQueryPermissionDenied(ProjectQueryError):
    pass


class ProjectQueryNotFound(ProjectQueryError):
    pass


@dataclass(frozen=True)
class ProjectQueryPage:
    items: tuple
    total: int
    limit: int
    offset: int


def user_has_any_project_role(*, user, roles):
    _require_active_user(user)
    return ProjectMembership.objects.filter(user=user, role__in=tuple(roles)).exists()


def query_user_projects(*, user, limit=50, offset=0):
    """Return only Projects with an active membership for ``user``."""
    _require_active_user(user)
    limit, offset = _validate_page(limit, offset)
    queryset = _with_current_role(
        Project.objects.filter(memberships__user=user), user
    ).order_by("project_code")
    total = queryset.count()
    return ProjectQueryPage(
        items=tuple(queryset[offset:offset + limit]),
        total=total,
        limit=limit,
        offset=offset,
    )


def get_project_detail(*, project_code, user):
    """Resolve a Project only after restricting the query to ``user`` memberships."""
    _require_active_user(user)
    project = _with_current_role(
        Project.objects.filter(project_code=project_code, memberships__user=user),
        user,
    ).first()
    if project is None:
        raise ProjectQueryNotFound("Project is unavailable.")
    return project


def query_project_members(*, project, user, limit=50, offset=0):
    _require_project_member(project=project, user=user)
    limit, offset = _validate_page(limit, offset)
    queryset = project.memberships.select_related("user").order_by(
        "user__username", "user_id"
    )
    total = queryset.count()
    return ProjectQueryPage(
        items=tuple(queryset[offset:offset + limit]),
        total=total,
        limit=limit,
        offset=offset,
    )


def query_core_audit_events(
    *, project, user, asset_code="", context_code="", event_type="",
    limit=50, offset=0,
):
    _require_project_member(project=project, user=user)
    limit, offset = _validate_page(limit, offset)
    queryset = CoreAuditEvent.objects.filter(project=project).select_related(
        "actor", "asset", "context", "subject_user"
    )
    if asset_code:
        queryset = queryset.filter(asset__asset_code=asset_code)
    if context_code:
        queryset = queryset.filter(context__context_code=context_code)
    if event_type:
        queryset = queryset.filter(event_type=event_type)
    queryset = queryset.order_by("-created_at", "-id")
    total = queryset.count()
    return ProjectQueryPage(
        items=tuple(queryset[offset:offset + limit]),
        total=total,
        limit=limit,
        offset=offset,
    )


def _require_active_user(user):
    if user is None or user.pk is None or not user.is_active:
        raise ProjectQueryPermissionDenied("An active authenticated user is required.")


def _require_project_member(*, project, user):
    _require_active_user(user)
    if get_project_role(project=project, user=user) is None:
        raise ProjectQueryNotFound("Project is unavailable.")


def _with_current_role(queryset, user):
    role = ProjectMembership.objects.filter(
        project_id=OuterRef("pk"), user=user
    ).values("role")[:1]
    return queryset.annotate(
        current_user_role=Subquery(role, output_field=CharField())
    )


def _validate_page(limit, offset):
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or limit > 200:
        raise ProjectQueryError("limit must be an integer between 1 and 200.")
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        raise ProjectQueryError("offset must be a non-negative integer.")
    return limit, offset
