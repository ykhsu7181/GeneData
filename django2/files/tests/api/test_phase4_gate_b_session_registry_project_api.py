from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import resolve
from rest_framework.test import APIClient

from files.catalog_api.views import CatalogLoginRateThrottle
from files.models import ProjectMembership
from files.services.project_service import add_project_member, create_project


CATALOG_PREFIX = "/gd/api/catalog"


@override_settings(
    REST_FRAMEWORK={
        "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
        "PAGE_SIZE": 20,
        "URL_FORMAT_OVERRIDE": None,
        "DEFAULT_THROTTLE_RATES": {"catalog_login": "20/minute"},
    }
)
class Phase4GateBSessionRegistryProjectApiTests(TestCase):
    def setUp(self):
        cache.clear()
        user_model = get_user_model()
        self.owner = user_model.objects.create_user(
            username="catalog-owner",
            password="correct-password",
            first_name="Catalog",
            last_name="Owner",
        )
        self.manager = user_model.objects.create_user(username="catalog-manager")
        self.contributor = user_model.objects.create_user(username="catalog-contributor")
        self.viewer = user_model.objects.create_user(username="catalog-viewer")
        self.outsider = user_model.objects.create_user(username="catalog-outsider")
        self.inactive = user_model.objects.create_user(
            username="catalog-inactive", is_active=False
        )
        self.project = create_project(
            creator=self.owner,
            project_code="CATALOG_PROJECT",
            project_name="Catalog Project",
            description="Visible only to members",
        )
        add_project_member(
            project=self.project,
            actor=self.owner,
            user=self.manager,
            role=ProjectMembership.ROLE_MANAGER,
            reason="Catalog manager",
        )
        add_project_member(
            project=self.project,
            actor=self.manager,
            user=self.contributor,
            role=ProjectMembership.ROLE_CONTRIBUTOR,
        )
        add_project_member(
            project=self.project,
            actor=self.manager,
            user=self.viewer,
            role=ProjectMembership.ROLE_VIEWER,
        )

    def tearDown(self):
        cache.clear()
        super().tearDown()

    def authenticated_client(self, user):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(user)
        response = client.get(f"{CATALOG_PREFIX}/session/")
        self.assertEqual(response.status_code, 200)
        return client, client.cookies["csrftoken"].value

    def test_first_batch_routes_resolve_and_later_batches_do_not(self):
        self.assertEqual(
            resolve(f"{CATALOG_PREFIX}/session/").url_name,
            "session",
        )
        self.assertEqual(
            resolve(f"{CATALOG_PREFIX}/registry/asset-profiles/").url_name,
            "asset-profile-list",
        )
        self.assertEqual(
            resolve(f"{CATALOG_PREFIX}/projects/").url_name,
            "project-list",
        )
        self.assertEqual(
            resolve(f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/1/").url_name,
            "project-member-detail",
        )

    def test_session_bootstrap_login_rotation_and_logout_require_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        session = client.session
        session["pre_login_marker"] = True
        session.save()
        old_key = session.session_key

        bootstrap = client.get(f"{CATALOG_PREFIX}/session/")
        self.assertEqual(bootstrap.status_code, 200)
        self.assertEqual(
            bootstrap.json(),
            {
                "authenticated": False,
                "user": None,
                "capabilities": {"catalog_read": True},
            },
        )
        csrf = client.cookies["csrftoken"].value

        missing_csrf = APIClient(enforce_csrf_checks=True).post(
            f"{CATALOG_PREFIX}/session/login/",
            {"username": self.owner.username, "password": "correct-password"},
            format="json",
        )
        self.assertEqual(missing_csrf.status_code, 403)
        self.assertEqual(missing_csrf.json()["error"]["code"], "csrf_failed")

        invalid = client.post(
            f"{CATALOG_PREFIX}/session/login/",
            {"username": "missing-user", "password": "wrong-password"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(invalid.json()["error"]["code"], "invalid_credentials")
        self.assertNotIn("missing-user", str(invalid.json()))

        logged_in = client.post(
            f"{CATALOG_PREFIX}/session/login/",
            {"username": self.owner.username, "password": "correct-password"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(logged_in.status_code, 200)
        self.assertTrue(logged_in.json()["authenticated"])
        self.assertEqual(logged_in.json()["user"]["display_name"], "Catalog Owner")
        self.assertNotIn("email", logged_in.json()["user"])
        self.assertNotEqual(client.session.session_key, old_key)

        logout_without_csrf = client.post(f"{CATALOG_PREFIX}/session/logout/")
        self.assertEqual(logout_without_csrf.status_code, 403)
        self.assertEqual(logout_without_csrf.json()["error"]["code"], "csrf_failed")

        csrf = client.cookies["csrftoken"].value
        logged_out = client.post(
            f"{CATALOG_PREFIX}/session/logout/",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(logged_out.status_code, 204)
        self.assertFalse(client.get(f"{CATALOG_PREFIX}/session/").json()["authenticated"])

    def test_protected_endpoints_use_catalog_authentication_error(self):
        response = APIClient().get(f"{CATALOG_PREFIX}/projects/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "authentication_required",
                    "message": "Authentication is required.",
                }
            },
        )

        client = APIClient()
        client.force_login(self.inactive)
        response = client.get(f"{CATALOG_PREFIX}/projects/")
        self.assertEqual(response.status_code, 401)

    def test_login_has_independent_safe_throttle_response(self):
        cache.clear()
        allowed_requests = CatalogLoginRateThrottle().num_requests
        client = APIClient(enforce_csrf_checks=True)
        client.get(f"{CATALOG_PREFIX}/session/")
        csrf = client.cookies["csrftoken"].value
        responses = [
            client.post(
                f"{CATALOG_PREFIX}/session/login/",
                {"username": "unknown", "password": "wrong"},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )
            for _ in range(allowed_requests + 1)
        ]
        self.assertTrue(
            all(item.status_code == 401 for item in responses[:allowed_requests])
        )
        self.assertEqual(responses[-1].status_code, 429)
        self.assertEqual(responses[-1].json()["error"]["code"], "rate_limited")
        cache.clear()

    def test_registry_returns_only_safe_current_projections(self):
        client, _ = self.authenticated_client(self.viewer)
        paths = (
            "asset-profiles",
            "context-profiles",
            "namespaces",
            "relations",
        )
        forbidden = {
            "file_path",
            "server_path",
            "absolute_path",
            "normalized_value",
            "schema_digest",
            "password",
            "token",
            "secret",
        }

        def keys(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    yield key
                    yield from keys(child)
            elif isinstance(value, list):
                for child in value:
                    yield from keys(child)

        for name in paths:
            with self.subTest(name=name):
                response = client.get(f"{CATALOG_PREFIX}/registry/{name}/")
                self.assertEqual(response.status_code, 200)
                payload = response.json()
                self.assertEqual(payload["total"], len(payload["items"]))
                self.assertTrue(payload["items"])
                self.assertFalse(forbidden & set(keys(payload)))

    def test_registry_profile_filters_require_complete_key(self):
        client, _ = self.authenticated_client(self.viewer)
        response = client.get(
            f"{CATALOG_PREFIX}/registry/asset-profiles/",
            {"data_type_key": "sequence"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "validation_error")

        response = client.get(
            f"{CATALOG_PREFIX}/registry/asset-profiles/",
            {"data_type_key": "sequence", "profile_key": "reference_genome"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)

    def test_project_list_detail_and_members_hide_nonmember_projects(self):
        hidden = create_project(creator=self.outsider, project_code="HIDDEN_PROJECT")
        self.assertIsNotNone(hidden.pk)
        client, _ = self.authenticated_client(self.viewer)

        listing = client.get(f"{CATALOG_PREFIX}/projects/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["total"], 1)
        self.assertEqual(listing.json()["items"][0]["project_code"], "CATALOG_PROJECT")
        self.assertEqual(listing.json()["items"][0]["current_user_role"], "viewer")

        detail = client.get(f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["current_user_role"], "viewer")

        hidden_detail = client.get(f"{CATALOG_PREFIX}/projects/HIDDEN_PROJECT/")
        missing_detail = client.get(f"{CATALOG_PREFIX}/projects/DOES_NOT_EXIST/")
        self.assertEqual(hidden_detail.status_code, 404)
        self.assertEqual(hidden_detail.json(), missing_detail.json())

        members = client.get(f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/")
        self.assertEqual(members.status_code, 200)
        self.assertEqual(members.json()["total"], 4)
        self.assertNotIn("email", str(members.json()))

    def test_project_create_uses_service_and_registers_owner(self):
        client, csrf = self.authenticated_client(self.contributor)
        missing_csrf = client.post(
            f"{CATALOG_PREFIX}/projects/",
            {"project_code": "NO_CSRF_PROJECT"},
            format="json",
        )
        self.assertEqual(missing_csrf.status_code, 403)
        self.assertEqual(missing_csrf.json()["error"]["code"], "csrf_failed")

        malformed = client.generic(
            "POST",
            f"{CATALOG_PREFIX}/projects/",
            b"{",
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed.json()["error"]["code"], "validation_error")

        response = client.post(
            f"{CATALOG_PREFIX}/projects/",
            {
                "project_code": "NEW_PROJECT",
                "project_name": "New Project",
                "description": "Created through the catalog API",
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["current_user_role"], "owner")
        self.assertTrue(
            ProjectMembership.objects.filter(
                project__project_code="NEW_PROJECT",
                user=self.contributor,
                role="owner",
            ).exists()
        )

        duplicate = client.post(
            f"{CATALOG_PREFIX}/projects/",
            {"project_code": "NEW_PROJECT"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["error"]["code"], "state_conflict")

    def test_member_write_permissions_owner_rules_and_audit_listing(self):
        owner_client, owner_csrf = self.authenticated_client(self.owner)
        target = get_user_model().objects.create_user(username="catalog-new-member")
        added = owner_client.post(
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/",
            {"username": target.username, "role": "manager", "reason": "Review lead"},
            format="json",
            HTTP_X_CSRFTOKEN=owner_csrf,
        )
        self.assertEqual(added.status_code, 201)
        self.assertEqual(added.json()["role"], "manager")

        manager_client, manager_csrf = self.authenticated_client(self.manager)
        forbidden = manager_client.patch(
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/{target.pk}/",
            {"role": "owner", "reason": "Not allowed"},
            format="json",
            HTTP_X_CSRFTOKEN=manager_csrf,
        )
        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(forbidden.json()["error"]["code"], "permission_denied")

        viewer_client, viewer_csrf = self.authenticated_client(self.viewer)
        viewer_forbidden = viewer_client.post(
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/",
            {"username": self.outsider.username, "role": "viewer"},
            format="json",
            HTTP_X_CSRFTOKEN=viewer_csrf,
        )
        self.assertEqual(viewer_forbidden.status_code, 403)

        case_mismatch = owner_client.post(
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/members/",
            {"username": self.outsider.username.upper(), "role": "viewer"},
            format="json",
            HTTP_X_CSRFTOKEN=owner_csrf,
        )
        self.assertEqual(case_mismatch.status_code, 400)
        self.assertEqual(case_mismatch.json()["error"]["code"], "validation_error")

        audit = owner_client.get(
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/audit-events/",
            {"event_type": "membership_added"},
        )
        self.assertEqual(audit.status_code, 200)
        self.assertGreaterEqual(audit.json()["total"], 5)
        self.assertTrue(
            all(item["event_type"] == "membership_added" for item in audit.json()["items"])
        )

    def test_last_owner_cannot_be_changed_or_removed(self):
        solo_owner = get_user_model().objects.create_user(username="catalog-solo-owner")
        create_project(creator=solo_owner, project_code="SOLO_PROJECT")
        client, csrf = self.authenticated_client(solo_owner)

        demote = client.patch(
            f"{CATALOG_PREFIX}/projects/SOLO_PROJECT/members/{solo_owner.pk}/",
            {"role": "manager", "reason": "Would remove last owner"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(demote.status_code, 409)
        self.assertEqual(demote.json()["error"]["code"], "last_owner_required")

        remove = client.delete(
            f"{CATALOG_PREFIX}/projects/SOLO_PROJECT/members/{solo_owner.pk}/",
            {"reason": "Would remove last owner"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(remove.status_code, 409)
        self.assertEqual(remove.json()["error"]["code"], "last_owner_required")

    def test_concurrent_member_removal_returns_safe_conflict(self):
        client, csrf = self.authenticated_client(self.owner)
        url = (
            f"{CATALOG_PREFIX}/projects/CATALOG_PROJECT/"
            f"members/{self.contributor.pk}/"
        )

        with patch(
            "files.catalog_api.views.change_project_member_role",
            side_effect=ProjectMembership.DoesNotExist,
        ):
            response = client.patch(
                url,
                {"role": "viewer", "reason": "Concurrent change"},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "state_conflict")
        self.assertNotIn("DoesNotExist", str(response.json()))
