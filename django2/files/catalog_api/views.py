from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.authentication import CSRFCheck, SessionAuthentication
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    ParseError,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from files.catalog_api.serializers import (
    AssetProfileFilterSerializer,
    ContextProfileFilterSerializer,
    ContextListFilterSerializer,
    ContextDraftUpdateSerializer,
    ContextTransitionSerializer,
    ExternalIdentifierCreateSerializer,
    ExternalIdentifierDeleteSerializer,
    CoreAuditEventOutputSerializer,
    DataAssetDraftUpdateSerializer,
    DataAssetListFilterSerializer,
    DataAssetTransitionSerializer,
    PaginationSerializer,
    ProjectAuditFilterSerializer,
    ProjectCreateSerializer,
    ProjectMemberAddSerializer,
    ProjectMemberDeleteSerializer,
    ProjectMemberRoleSerializer,
    ProjectMembershipOutputSerializer,
    ProjectOutputSerializer,
    ReviewQueueFilterSerializer,
    SessionLoginSerializer,
    project_context_profile,
    project_namespace,
    project_profile,
    project_relation,
    user_by_exact_username,
)
from files.models import ProjectMembership
from files.services.data_asset_access_service import (
    build_data_asset_file_response, resolve_file_code_content_access,
)
from files.services.jbrowse_asset_config_service import (
    get_jbrowse_asset_config, get_jbrowse_asset_status,
)
from files.services.context_query_service import (
    ContextQueryError, ContextQueryNotFound, available_context_actions,
    get_context_detail, get_visible_context, query_contexts,
)
from files.services.context_service import (
    ContextServiceError, ContextPermissionDenied, ContextConflictError,
    ContextContentConflict, ContextRelationCodeInput,
    update_context_draft, transition_context,
)
from files.services.external_identifier_service import (
    ExternalIdentifierServiceError, ExternalIdentifierConflict,
    ExternalIdentifierPermissionDenied, add_external_identifier,
    remove_external_identifier, project_external_identifier,
)
from files.services.core_audit_service import compute_core_audit_digest
from files.services.core_content_snapshot import asset_content_snapshot
from files.services.data_asset_query_service import (
    DataAssetQueryError,
    DataAssetQueryNotFound,
    DataAssetReviewPermissionDenied,
    available_data_asset_actions,
    get_data_asset_detail,
    get_visible_data_asset,
    query_data_assets,
    query_review_assets,
)
from files.services.data_asset_registry_service import load_data_asset_registry
from files.services.data_asset_service import (
    AssetContextCodeInput,
    AssetRelationCodeInput,
    DataAssetConflictError,
    DataAssetContentConflict,
    DataAssetPermissionDenied,
    DataAssetServiceError,
    transition_data_asset,
    update_data_asset_draft,
)
from files.services.project_query_service import (
    ProjectQueryError,
    ProjectQueryNotFound,
    ProjectQueryPermissionDenied,
    get_project_detail,
    query_core_audit_events,
    query_project_members,
    query_user_projects,
    user_has_any_project_role,
)
from files.services.project_service import (
    LastProjectOwnerError,
    ProjectMembershipConflict,
    ProjectPermissionDenied,
    ProjectServiceError,
    add_project_member,
    can_project_action,
    change_project_member_role,
    create_project,
    remove_project_member,
)


class CatalogLoginRateThrottle(SimpleRateThrottle):
    scope = "catalog_login"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class CatalogAPIView(APIView):
    authentication_classes = (SessionAuthentication,)
    permission_classes = (AllowAny,)

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        if isinstance(exc, Throttled):
            return catalog_error(
                "rate_limited",
                "Too many requests. Try again later.",
                status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if isinstance(exc, (ParseError, UnsupportedMediaType)):
            return catalog_error(
                "validation_error",
                "Request validation failed.",
                status.HTTP_400_BAD_REQUEST,
            )
        if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
            return catalog_error(
                "authentication_required",
                "Authentication is required.",
                status.HTTP_401_UNAUTHORIZED,
            )
        if isinstance(exc, PermissionDenied):
            code = "csrf_failed" if "CSRF" in str(exc) else "permission_denied"
            message = "CSRF verification failed." if code == "csrf_failed" else "Permission denied."
            return catalog_error(code, message, status.HTTP_403_FORBIDDEN)
        return response


class CatalogAuthenticatedAPIView(CatalogAPIView):
    permission_classes = (IsAuthenticated,)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(CatalogAPIView):
    def get(self, request):
        get_token(request._request)
        return Response(_session_payload(request.user))


class SessionLoginView(CatalogAPIView):
    throttle_classes = (CatalogLoginRateThrottle,)

    def post(self, request):
        enforce_csrf(request)
        serializer = SessionLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        user = authenticate(
            request=request._request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            return catalog_error(
                "invalid_credentials",
                "Invalid username or password.",
                status.HTTP_401_UNAUTHORIZED,
            )
        login(request._request, user)
        return Response(_session_payload(user))


class SessionLogoutView(CatalogAuthenticatedAPIView):
    def post(self, request):
        require_authenticated(request)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssetProfileRegistryView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        query = AssetProfileFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        registry = load_data_asset_registry()
        wanted = (query.validated_data["data_type_key"], query.validated_data["profile_key"])
        items = []
        for key in registry.profile_keys:
            if any(wanted) and key != wanted:
                continue
            profile = registry.resolve_current_asset_profile(*key)
            if not profile.deprecated:
                items.append(project_profile(profile))
        return Response({"items": items, "total": len(items)})


class ContextProfileRegistryView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        query = ContextProfileFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        registry = load_data_asset_registry()
        wanted = (query.validated_data["context_type_key"], query.validated_data["profile_key"])
        items = []
        for key in registry.context_profile_keys:
            if any(wanted) and key != wanted:
                continue
            profile = registry.resolve_current_context_profile(*key)
            if not profile.deprecated:
                items.append(project_context_profile(profile))
        return Response({"items": items, "total": len(items)})


class NamespaceRegistryView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        registry = load_data_asset_registry()
        items = [
            project_namespace(registry.resolve_current_namespace(key))
            for key in registry.namespace_keys
            if not registry.resolve_current_namespace(key).deprecated
        ]
        return Response({"items": items, "total": len(items)})


class RelationRegistryView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        registry = load_data_asset_registry()
        items = [
            project_relation(registry.resolve_current_relation(key))
            for key in registry.relation_keys
            if not registry.resolve_current_relation(key).deprecated
        ]
        return Response({"items": items, "total": len(items)})


class DataAssetListView(CatalogAPIView):
    def get(self, request):
        query = DataAssetListFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_data_assets(user=request.user, **query.validated_data)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        return Response({
            "items": tuple(_data_asset_list_item(item) for item in page.items),
            "total": page.total,
            "limit": page.limit,
            "offset": page.offset,
        })


class DataAssetDetailView(CatalogAPIView):
    def get(self, request, asset_code):
        try:
            detail = get_data_asset_detail(asset_code=asset_code, user=request.user)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        return Response(detail)


class DataAssetFileContentView(CatalogAPIView):
    def get(self, request, asset_code, file_code):
        decision, data_file = resolve_file_code_content_access(
            file_code, user=request.user, asset_code=asset_code,
        )
        if not decision.allowed or data_file is None:
            return not_found()
        decision, response = build_data_asset_file_response(
            decision.membership.asset, data_file, user=request.user,
        )
        if not decision.allowed or response is None:
            return not_found()
        return response

    def head(self, request, asset_code, file_code):
        # The same service gates GET and HEAD; proxy Range handling is a
        # separate deployment acceptance check.
        return self.get(request, asset_code, file_code)


class DataAssetJBrowseStatusView(CatalogAPIView):
    def get(self, request, asset_code):
        try:
            asset = get_visible_data_asset(asset_code=asset_code, user=request.user)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        browse_status = get_jbrowse_asset_status(asset, user=request.user)
        return Response(_public_jbrowse_status(browse_status))


class DataAssetJBrowseConfigView(CatalogAPIView):
    def get(self, request, asset_code):
        try:
            asset = get_visible_data_asset(asset_code=asset_code, user=request.user)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        config, browse_status = get_jbrowse_asset_config(asset, user=request.user)
        public_status = _public_jbrowse_status(browse_status)
        return Response({"status": public_status["status"], "config": config})


class ReviewQueueView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        query = ReviewQueueFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_review_assets(user=request.user, **query.validated_data)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        return Response({
            "items": page.items, "total": page.total,
            "limit": page.limit, "offset": page.offset,
        })


class DataAssetDraftUpdateView(CatalogAuthenticatedAPIView):
    def patch(self, request, asset_code):
        require_authenticated(request)
        serializer = DataAssetDraftUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            asset = get_visible_data_asset(asset_code=asset_code, user=request.user)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        payload = dict(serializer.validated_data)
        digest = payload.pop("content_digest")
        if "context_links" in payload:
            payload["context_links"] = tuple(
                AssetContextCodeInput(**item) for item in payload["context_links"]
            )
        if "asset_relations" in payload:
            payload["asset_relations"] = tuple(
                AssetRelationCodeInput(**item) for item in payload["asset_relations"]
            )
        try:
            updated = update_data_asset_draft(
                asset=asset,
                actor=request.user,
                expected_content_digest=digest,
                **payload,
            )
        except DataAssetServiceError as exc:
            return data_asset_service_error(exc)
        return Response({
            "asset_code": updated.asset_code,
            "status": updated.status,
            "content_digest": compute_core_audit_digest(
                asset_content_snapshot(updated)
            ),
            "updated_at": updated.updated_at,
        })


class DataAssetTransitionView(CatalogAuthenticatedAPIView):
    def post(self, request, asset_code):
        require_authenticated(request)
        serializer = DataAssetTransitionSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            asset = get_visible_data_asset(asset_code=asset_code, user=request.user)
        except DataAssetQueryError as exc:
            return data_asset_query_error(exc)
        try:
            updated = transition_data_asset(
                asset=asset, actor=request.user, **serializer.validated_data
            )
        except DataAssetServiceError as exc:
            return data_asset_service_error(exc)
        return Response({
            "asset_code": updated.asset_code,
            "status": updated.status,
            "available_actions": available_data_asset_actions(
                asset=updated, user=request.user
            ),
            "updated_at": updated.updated_at,
            "published_at": updated.published_at,
        })


class ContextListView(CatalogAPIView):
    def get(self, request):
        query = ContextListFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_contexts(user=request.user, **query.validated_data)
        except ContextQueryError as exc:
            return context_query_error(exc)
        return Response({
            "items": page.items, "total": page.total,
            "limit": page.limit, "offset": page.offset,
        })


class ContextDetailView(CatalogAPIView):
    def get(self, request, context_code):
        try:
            return Response(get_context_detail(context_code=context_code, user=request.user))
        except ContextQueryError as exc:
            return context_query_error(exc)


class ContextDraftUpdateView(CatalogAPIView):
    parser_classes = (JSONParser,)

    def patch(self, request, context_code):
        try:
            context = get_visible_context(context_code=context_code, user=request.user)
        except ContextQueryError as exc:
            return context_query_error(exc)
        serializer = ContextDraftUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        payload = dict(serializer.validated_data)
        digest = payload.pop("content_digest")
        if "relations" in payload:
            payload["relations"] = tuple(ContextRelationCodeInput(**row) for row in payload["relations"])
        try:
            result = update_context_draft(
                context=context, actor=request.user, expected_content_digest=digest, **payload
            )
        except ContextServiceError as exc:
            return context_service_error(exc)
        updated = result.context
        return Response({
            "context_code": updated.context_code, "status": updated.status,
            "content_digest": result.content_digest,
            "updated_at": updated.updated_at,
        })


class ContextTransitionView(CatalogAPIView):
    parser_classes = (JSONParser,)

    def post(self, request, context_code):
        try:
            context = get_visible_context(context_code=context_code, user=request.user)
        except ContextQueryError as exc:
            return context_query_error(exc)
        serializer = ContextTransitionSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            updated = transition_context(context=context, actor=request.user, **serializer.validated_data)
        except ContextServiceError as exc:
            return context_service_error(exc)
        return Response({
            "context_code": updated.context_code, "status": updated.status,
            "available_actions": available_context_actions(context=updated, user=request.user),
            "updated_at": updated.updated_at,
        })


class ExternalIdentifierView(CatalogAPIView):
    """Shared protocol adapter; all target writes remain in the identifier service."""
    parser_classes = (JSONParser,)
    target_kind = None

    def resolve_target(self, request, codes):
        if self.target_kind == "context":
            return get_visible_context(context_code=codes["context_code"], user=request.user)
        return get_visible_data_asset(asset_code=codes["asset_code"], user=request.user)

    def post(self, request, **codes):
        try:
            target = self.resolve_target(request, codes)
        except (ContextQueryNotFound, DataAssetQueryNotFound):
            return not_found()
        require_authenticated(request)
        serializer = ExternalIdentifierCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            identifier = add_external_identifier(
                actor=request.user, **{self.target_kind: target},
                namespace_key=serializer.validated_data["namespace_key"],
                display_value=serializer.validated_data["value"],
            )
        except ExternalIdentifierServiceError as exc:
            return external_identifier_service_error(exc)
        return Response(project_external_identifier(identifier), status=status.HTTP_201_CREATED)

    def delete(self, request, identifier_id, **codes):
        try:
            target = self.resolve_target(request, codes)
        except (ContextQueryNotFound, DataAssetQueryNotFound):
            return not_found()
        require_authenticated(request)
        serializer = ExternalIdentifierDeleteSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        identifier = target.external_identifiers.filter(pk=identifier_id).first()
        if identifier is None:
            return not_found()
        try:
            remove_external_identifier(identifier=identifier, actor=request.user)
        except ExternalIdentifierServiceError as exc:
            return external_identifier_service_error(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContextExternalIdentifierView(ExternalIdentifierView):
    target_kind = "context"


class AssetExternalIdentifierView(ExternalIdentifierView):
    target_kind = "asset"


class ProjectListCreateView(CatalogAuthenticatedAPIView):
    def get(self, request):
        require_authenticated(request)
        query = PaginationSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_user_projects(user=request.user, **query.validated_data)
        except ProjectQueryError as exc:
            return project_query_error(exc)
        return paginated_response(page, ProjectOutputSerializer)

    def post(self, request):
        require_authenticated(request)
        serializer = ProjectCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            project = create_project(
                creator=request.user,
                **serializer.validated_data,
            )
        except IntegrityError:
            return catalog_error(
                "state_conflict",
                "Project could not be created.",
                status.HTTP_409_CONFLICT,
            )
        except ProjectServiceError as exc:
            return project_service_error(exc)
        project.current_user_role = ProjectMembership.ROLE_OWNER
        return Response(ProjectOutputSerializer(project).data, status=status.HTTP_201_CREATED)


class ProjectDetailView(CatalogAuthenticatedAPIView):
    def get(self, request, project_code):
        require_authenticated(request)
        project, error = resolve_project(project_code, request.user)
        if error:
            return error
        return Response(ProjectOutputSerializer(project).data)


class ProjectMemberListCreateView(CatalogAuthenticatedAPIView):
    def get(self, request, project_code):
        require_authenticated(request)
        project, error = resolve_project(project_code, request.user)
        if error:
            return error
        query = PaginationSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_project_members(
                project=project, user=request.user, **query.validated_data
            )
        except ProjectQueryError as exc:
            return project_query_error(exc)
        return paginated_response(page, ProjectMembershipOutputSerializer)

    def post(self, request, project_code):
        require_authenticated(request)
        project, error = resolve_project(project_code, request.user)
        if error:
            return error
        if not can_project_action(project=project, user=request.user, action="manage_members"):
            return permission_denied()
        serializer = ProjectMemberAddSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        target = user_by_exact_username(serializer.validated_data["username"])
        if target is None:
            return validation_error({"username": ["User is unavailable."]})
        try:
            membership = add_project_member(
                project=project,
                actor=request.user,
                user=target,
                role=serializer.validated_data["role"],
                reason=serializer.validated_data["reason"],
            )
        except ProjectServiceError as exc:
            return project_service_error(exc)
        membership = ProjectMembership.objects.select_related("user").get(pk=membership.pk)
        return Response(
            ProjectMembershipOutputSerializer(membership).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectMemberDetailView(CatalogAuthenticatedAPIView):
    def patch(self, request, project_code, user_id):
        require_authenticated(request)
        project, membership, error = resolve_member_target(
            project_code, user_id, request.user
        )
        if error:
            return error
        serializer = ProjectMemberRoleSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            membership = change_project_member_role(
                project=project,
                actor=request.user,
                user=membership.user,
                role=serializer.validated_data["role"],
                reason=serializer.validated_data["reason"],
            )
        except ProjectMembership.DoesNotExist:
            return membership_changed_conflict()
        except ProjectServiceError as exc:
            return project_service_error(exc)
        membership = ProjectMembership.objects.select_related("user").get(pk=membership.pk)
        return Response(ProjectMembershipOutputSerializer(membership).data)

    def delete(self, request, project_code, user_id):
        require_authenticated(request)
        project, membership, error = resolve_member_target(
            project_code, user_id, request.user
        )
        if error:
            return error
        serializer = ProjectMemberDeleteSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error(serializer.errors)
        try:
            remove_project_member(
                project=project,
                actor=request.user,
                user=membership.user,
                reason=serializer.validated_data["reason"],
            )
        except ProjectMembership.DoesNotExist:
            return membership_changed_conflict()
        except ProjectServiceError as exc:
            return project_service_error(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectAuditEventListView(CatalogAuthenticatedAPIView):
    def get(self, request, project_code):
        require_authenticated(request)
        project, error = resolve_project(project_code, request.user)
        if error:
            return error
        query = ProjectAuditFilterSerializer(data=request.query_params)
        if not query.is_valid():
            return validation_error(query.errors)
        try:
            page = query_core_audit_events(
                project=project, user=request.user, **query.validated_data
            )
        except ProjectQueryError as exc:
            return project_query_error(exc)
        return paginated_response(page, CoreAuditEventOutputSerializer)


def require_authenticated(request):
    user = request.user
    if not user or not user.is_authenticated or not user.is_active:
        raise NotAuthenticated()


def _data_asset_list_item(item):
    fields = (
        "asset_code", "name", "project_code", "data_type_key", "profile_key",
        "version", "status", "visibility", "description", "metadata", "updated_at",
    )
    return {key: item[key] for key in fields if key in item}


def enforce_csrf(request):
    check = CSRFCheck(lambda csrf_request: None)
    check.process_request(request._request)
    reason = check.process_view(request._request, None, (), {})
    if reason:
        raise PermissionDenied(f"CSRF Failed: {reason}")


def resolve_project(project_code, user):
    try:
        return get_project_detail(project_code=project_code, user=user), None
    except ProjectQueryError as exc:
        return None, project_query_error(exc)


def resolve_member_target(project_code, user_id, actor):
    project, error = resolve_project(project_code, actor)
    if error:
        return None, None, error
    if not can_project_action(project=project, user=actor, action="manage_members"):
        return None, None, permission_denied()
    membership = (
        ProjectMembership.objects.select_related("user")
        .filter(project=project, user_id=user_id)
        .first()
    )
    if membership is None:
        return None, None, not_found()
    return project, membership, None


def paginated_response(page, serializer_class):
    return Response(
        {
            "items": serializer_class(page.items, many=True).data,
            "total": page.total,
            "limit": page.limit,
            "offset": page.offset,
        }
    )


def _session_payload(user):
    authenticated = bool(user and user.is_authenticated and user.is_active)
    if not authenticated:
        return {
            "authenticated": False,
            "user": None,
            "capabilities": {"catalog_read": True},
        }
    return {
        "authenticated": True,
        "user": {
            "username": user.get_username(),
            "display_name": user.get_full_name() or user.get_username(),
        },
        "capabilities": {
            "catalog_read": True,
            "project_create": True,
            "review_queue": user_has_any_project_role(
                user=user,
                roles=(ProjectMembership.ROLE_OWNER, ProjectMembership.ROLE_MANAGER),
            ),
        },
    }


def project_query_error(exc):
    if isinstance(exc, ProjectQueryNotFound):
        return not_found()
    if isinstance(exc, ProjectQueryPermissionDenied):
        return catalog_error(
            "authentication_required",
            "Authentication is required.",
            status.HTTP_401_UNAUTHORIZED,
        )
    return validation_error({"query": ["Invalid query parameters."]})


def data_asset_query_error(exc):
    if isinstance(exc, DataAssetQueryNotFound):
        return not_found()
    if isinstance(exc, DataAssetReviewPermissionDenied):
        return permission_denied()
    return validation_error({"query": ["Invalid query parameters."]})


_PUBLIC_JBROWSE_STATUS_CODES = frozenset({
    "ready",
    "annotation_gff_missing",
    "genome_fasta_missing",
    "fasta_index_missing",
    "tabix_index_missing",
    "file_not_current",
    "file_not_available",
    "file_checksum_unverified",
    "file_missing",
    "fasta_index_stale",
    "tabix_index_stale",
    "annotation_gff_not_bgzip",
    "tabix_index_invalid",
    "reference_invalid",
    "fasta_fai_mismatch",
    "fasta_fai_length_mismatch",
})


def _public_jbrowse_status(browse_status):
    # Only expose file-readiness reasons reached after both assets are
    # authorized. Unknown and relation/target failures remain indistinguishable.
    if browse_status.get("status") in _PUBLIC_JBROWSE_STATUS_CODES:
        return browse_status
    return {"status": "asset_unavailable", "ready": False}


def data_asset_service_error(exc):
    if isinstance(exc, DataAssetContentConflict):
        return catalog_error(
            "content_conflict",
            "The DataAsset changed after it was read.",
            status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, DataAssetConflictError):
        return catalog_error(
            "state_conflict",
            "The DataAsset conflicts with its current state.",
            status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, DataAssetPermissionDenied):
        return permission_denied()
    return validation_error({"request": ["The requested DataAsset change is invalid."]})


def context_query_error(exc):
    if isinstance(exc, ContextQueryNotFound):
        return not_found()
    return validation_error({"query": ["Invalid query parameters."]})


def context_service_error(exc):
    if isinstance(exc, ContextContentConflict):
        return catalog_error("content_conflict", "The Context changed after it was read.", 409)
    if isinstance(exc, ContextConflictError):
        return catalog_error("state_conflict", "The Context conflicts with its current state.", 409)
    if isinstance(exc, ContextPermissionDenied):
        return permission_denied()
    return validation_error({"request": ["The requested Context change is invalid."]})


def external_identifier_service_error(exc):
    if isinstance(exc, ExternalIdentifierPermissionDenied):
        return permission_denied()
    if isinstance(exc, ExternalIdentifierConflict):
        return catalog_error("state_conflict", "The external identifier conflicts with current state.", 409)
    return validation_error({"request": ["The requested external identifier change is invalid."]})


def project_service_error(exc):
    if isinstance(exc, LastProjectOwnerError):
        return catalog_error(
            "last_owner_required",
            "A Project must retain at least one owner.",
            status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, ProjectMembershipConflict):
        return catalog_error(
            "state_conflict",
            "The Project membership conflicts with current state.",
            status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, ProjectPermissionDenied):
        return permission_denied()
    return validation_error({"request": ["The requested Project change is invalid."]})


def validation_error(fields):
    return catalog_error(
        "validation_error",
        "Request validation failed.",
        status.HTTP_400_BAD_REQUEST,
        fields=fields,
    )


def permission_denied():
    return catalog_error(
        "permission_denied", "Permission denied.", status.HTTP_403_FORBIDDEN
    )


def membership_changed_conflict():
    return catalog_error(
        "state_conflict",
        "The Project membership changed before the request completed.",
        status.HTTP_409_CONFLICT,
    )


def not_found():
    return catalog_error("not_found", "Not found.", status.HTTP_404_NOT_FOUND)


def catalog_error(code, message, http_status, fields=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return Response({"error": error}, status=http_status)
