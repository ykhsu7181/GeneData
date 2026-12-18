from django.urls import path

from files.catalog_api.views import (
    AssetProfileRegistryView,
    ContextProfileRegistryView,
    DataAssetDetailView,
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
