from django.urls import path

from files.catalog_api.views import (
    AssetProfileRegistryView,
    ContextProfileRegistryView,
    ContextListView,
    ContextDetailView,
    ContextDraftUpdateView,
    ContextTransitionView,
    ContextExternalIdentifierView,
    AssetExternalIdentifierView,
    DataAssetDetailView,
    DataAssetFileContentView,
    DataAssetJBrowseStatusView,
    DataAssetJBrowseConfigView,
    DataAssetDraftUpdateView,
    DataAssetListView,
    DataAssetTransitionView,
    NamespaceRegistryView,
    ProjectAuditEventListView,
    ProjectDetailView,
    ProjectListCreateView,
    ProjectMemberDetailView,
    ProjectMemberListCreateView,
    RelationRegistryView,
    ReviewQueueView,
    SessionLoginView,
    SessionLogoutView,
    SessionView,
)


app_name = "catalog"

urlpatterns = [
    path("session/", SessionView.as_view(), name="session"),
    path("session/login/", SessionLoginView.as_view(), name="session-login"),
    path("session/logout/", SessionLogoutView.as_view(), name="session-logout"),
    path(
        "registry/asset-profiles/",
        AssetProfileRegistryView.as_view(),
        name="asset-profile-list",
    ),
    path(
        "registry/context-profiles/",
        ContextProfileRegistryView.as_view(),
        name="context-profile-list",
    ),
    path(
        "registry/namespaces/",
        NamespaceRegistryView.as_view(),
        name="namespace-list",
    ),
    path(
        "registry/relations/",
        RelationRegistryView.as_view(),
        name="relation-list",
    ),
    path("assets/", DataAssetListView.as_view(), name="asset-list"),
    path("contexts/", ContextListView.as_view(), name="context-list"),
    path("contexts/<str:context_code>/", ContextDetailView.as_view(), name="context-detail"),
    path("contexts/<str:context_code>/draft/", ContextDraftUpdateView.as_view(), name="context-draft-update"),
    path("contexts/<str:context_code>/transitions/", ContextTransitionView.as_view(), name="context-transition"),
    path(
        "contexts/<str:context_code>/external-identifiers/",
        ContextExternalIdentifierView.as_view(http_method_names=["post", "options"]),
        name="context-identifier-create",
    ),
    path(
        "contexts/<str:context_code>/external-identifiers/<int:identifier_id>/",
        ContextExternalIdentifierView.as_view(http_method_names=["delete", "options"]),
        name="context-identifier-delete",
    ),
    path(
        "assets/<str:asset_code>/external-identifiers/",
        AssetExternalIdentifierView.as_view(http_method_names=["post", "options"]),
        name="asset-identifier-create",
    ),
    path(
        "assets/<str:asset_code>/external-identifiers/<int:identifier_id>/",
        AssetExternalIdentifierView.as_view(http_method_names=["delete", "options"]),
        name="asset-identifier-delete",
    ),
    path(
        "assets/<str:asset_code>/",
        DataAssetDetailView.as_view(),
        name="asset-detail",
    ),
    path(
        "assets/<str:asset_code>/draft/",
        DataAssetDraftUpdateView.as_view(),
        name="asset-draft-update",
    ),
    path(
        "assets/<str:asset_code>/transitions/",
        DataAssetTransitionView.as_view(),
        name="asset-transition",
    ),
    path(
        "assets/<str:asset_code>/files/<str:file_code>/content/",
        DataAssetFileContentView.as_view(),
        name="asset-file-content",
    ),
    path(
        "assets/<str:asset_code>/jbrowse/status/",
        DataAssetJBrowseStatusView.as_view(),
        name="asset-jbrowse-status",
    ),
    path(
        "assets/<str:asset_code>/jbrowse/config/",
        DataAssetJBrowseConfigView.as_view(),
        name="asset-jbrowse-config",
    ),
    path("reviews/", ReviewQueueView.as_view(), name="review-list"),
    path("projects/", ProjectListCreateView.as_view(), name="project-list"),
    path(
        "projects/<str:project_code>/",
        ProjectDetailView.as_view(),
        name="project-detail",
    ),
    path(
        "projects/<str:project_code>/members/",
        ProjectMemberListCreateView.as_view(),
        name="project-member-list",
    ),
    path(
        "projects/<str:project_code>/members/<int:user_id>/",
        ProjectMemberDetailView.as_view(),
        name="project-member-detail",
    ),
    path(
        "projects/<str:project_code>/audit-events/",
        ProjectAuditEventListView.as_view(),
        name="project-audit-list",
    ),
]
