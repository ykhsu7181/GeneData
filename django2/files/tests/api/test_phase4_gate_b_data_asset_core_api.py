from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import resolve
from rest_framework.test import APIClient

from files.models import DataAsset, DataFile, ProjectMembership
from files.services.context_service import create_context
from files.services.data_asset_service import (
    AssetContextInput,
    AssetFileInput,
    create_data_asset,
)
from files.services.project_service import add_project_member, create_project


CATALOG_PREFIX = "/gd/api/catalog"


class Phase4GateBDataAssetCoreApiTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="asset-api-owner")
        self.contributor = users.create_user(username="asset-api-contributor")
        self.viewer = users.create_user(username="asset-api-viewer")
        self.outsider = users.create_user(username="asset-api-outsider")
        self.project = create_project(
            creator=self.owner, project_code="ASSET_API_PROJECT"
        )
        add_project_member(
            project=self.project,
            actor=self.owner,
            user=self.contributor,
            role=ProjectMembership.ROLE_CONTRIBUTOR,
        )
        add_project_member(
            project=self.project,
            actor=self.owner,
            user=self.viewer,
            role=ProjectMembership.ROLE_VIEWER,
        )
        self.sample = create_context(
            context_code="ASSET_API_SAMPLE",
            project=self.project,
            context_type_key="sample",
            profile_key="basic_sample",
            actor=self.owner,
            metadata={"tissue": "leaf"},
        )
        self.data_file = DataFile.objects.create(
            file_code="ASSET_API_FILE",
            file_name="reads.fastq.gz",
            file_path="/not/exposed/reads.fastq.gz",
            file_size=100,
            sha256="a" * 64,
        )
        self.asset = create_data_asset(
            asset_code="ASSET_API_READS",
            project=self.project,
            data_type_key="sequence",
            profile_key="raw_read_collection",
            created_by=self.owner,
            name="RNA reads",
            metadata={
                "library_layout": "paired",
                "platform": "Illumina",
                "library_strategy": "RNA-Seq",
            },
            file_memberships=[
                AssetFileInput(self.data_file, "read_fastq", is_primary=True)
            ],
            context_links=[
                AssetContextInput(self.sample, "source_sample")
            ],
        )

    def client_for(self, user):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(user)
        self.assertEqual(client.get(f"{CATALOG_PREFIX}/session/").status_code, 200)
        return client, client.cookies["csrftoken"].value

    def test_four_core_routes_resolve(self):
        self.assertEqual(resolve(f"{CATALOG_PREFIX}/assets/").url_name, "asset-list")
        self.assertEqual(
            resolve(f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/").url_name,
            "asset-detail",
        )
        self.assertEqual(
            resolve(
                f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/draft/"
            ).url_name,
            "asset-draft-update",
        )
        self.assertEqual(
            resolve(
                f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/transitions/"
            ).url_name,
            "asset-transition",
        )

    def test_anonymous_sees_only_released_public_safe_projection(self):
        client = APIClient()
        self.assertEqual(client.get(f"{CATALOG_PREFIX}/assets/").json()["total"], 0)
        hidden = client.get(
            f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        )
        self.assertEqual(hidden.status_code, 404)

        DataAsset.objects.filter(pk=self.asset.pk).update(
            status=DataAsset.STATUS_RELEASED,
            visibility=DataAsset.VISIBILITY_PUBLIC,
        )
        response = client.get(
            f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertNotIn("project_code", body)
        self.assertEqual(
            body["metadata"],
            {"library_layout": "paired", "platform": "Illumina"},
        )
        self.assertNotIn("file_path", str(body))
        self.assertEqual(body["available_actions"], [])

    def test_member_list_filters_and_detail_include_edit_contract(self):
        client, _ = self.client_for(self.owner)
        response = client.get(
            f"{CATALOG_PREFIX}/assets/",
            {"q": "RNA", "status": "draft", "project_code": self.project.project_code},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)
        self.assertNotIn("files", response.json()["items"][0])
        self.assertNotIn("content_digest", response.json()["items"][0])
        detail = client.get(
            f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        ).json()
        self.assertEqual(detail["project_code"], self.project.project_code)
        self.assertEqual(len(detail["content_digest"]), 64)
        self.assertEqual(detail["files"][0]["file_code"], self.data_file.file_code)
        self.assertNotIn("file_path", str(detail))
        self.assertEqual(detail["available_actions"], ["submit"])

        invalid = client.get(f"{CATALOG_PREFIX}/assets/", {"unexpected": "x"})
        self.assertEqual(invalid.status_code, 400)

    def test_draft_update_requires_csrf_and_exact_content_digest(self):
        client, csrf = self.client_for(self.owner)
        detail_url = f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        update_url = f"{detail_url}draft/"
        digest = client.get(detail_url).json()["content_digest"]

        missing_csrf = client.patch(
            update_url,
            {"content_digest": digest, "name": "renamed"},
            format="json",
        )
        self.assertEqual(missing_csrf.status_code, 403)

        updated = client.patch(
            update_url,
            {"content_digest": digest, "name": "renamed"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertNotEqual(updated.json()["content_digest"], digest)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.name, "renamed")

        stale = client.patch(
            update_url,
            {"content_digest": digest, "name": "stale write"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["error"]["code"], "content_conflict")
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.name, "renamed")

    def test_draft_update_accepts_context_codes_but_not_file_changes(self):
        client, csrf = self.client_for(self.owner)
        detail_url = f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        digest = client.get(detail_url).json()["content_digest"]
        response = client.patch(
            f"{detail_url}draft/",
            {
                "content_digest": digest,
                "context_links": [{
                    "context_code": self.sample.context_code,
                    "relation_type": "source_sample",
                    "position": 0,
                }],
                "file_memberships": [],
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("file_memberships", response.json()["error"]["fields"])

    def test_draft_update_resolves_context_and_asset_relation_codes_in_service(self):
        replacement_sample = create_context(
            context_code="ASSET_API_SAMPLE_TWO",
            project=self.project,
            context_type_key="sample",
            profile_key="basic_sample",
            actor=self.owner,
            metadata={"tissue": "root"},
        )
        previous = create_data_asset(
            asset_code="ASSET_API_PREVIOUS",
            project=self.project,
            data_type_key="sequence",
            profile_key="raw_read_collection",
            created_by=self.owner,
        )
        client, csrf = self.client_for(self.owner)
        detail_url = f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        digest = client.get(detail_url).json()["content_digest"]
        response = client.patch(
            f"{detail_url}draft/",
            {
                "content_digest": digest,
                "context_links": [{
                    "context_code": replacement_sample.context_code,
                    "relation_type": "source_sample",
                    "position": 0,
                }],
                "asset_relations": [{
                    "target_asset_code": previous.asset_code,
                    "relation_type": "supersedes",
                }],
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(
            self.asset.context_links.filter(context=replacement_sample).exists()
        )
        self.assertTrue(
            self.asset.outgoing_asset_relations.filter(target_asset=previous).exists()
        )

    def test_hidden_and_missing_relation_targets_have_the_same_response(self):
        other_project = create_project(
            creator=self.outsider, project_code="ASSET_API_OTHER_PROJECT"
        )
        hidden = create_data_asset(
            asset_code="ASSET_API_HIDDEN_TARGET",
            project=other_project,
            data_type_key="sequence",
            profile_key="raw_read_collection",
            created_by=self.outsider,
        )
        client, csrf = self.client_for(self.owner)
        detail_url = f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/"
        digest = client.get(detail_url).json()["content_digest"]

        def attempt(target_code):
            return client.patch(
                f"{detail_url}draft/",
                {
                    "content_digest": digest,
                    "asset_relations": [{
                        "target_asset_code": target_code,
                        "relation_type": "supersedes",
                    }],
                },
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )

        hidden_response = attempt(hidden.asset_code)
        missing_response = attempt("ASSET_API_MISSING_TARGET")
        self.assertEqual(hidden_response.status_code, 400)
        self.assertEqual(hidden_response.json(), missing_response.json())

    def test_transition_enforces_roles_states_and_contributor_ownership(self):
        self.sample.status = "active"
        self.sample.save(update_fields=["status", "updated_at"])
        self.data_file.availability_status = DataFile.AVAILABILITY_AVAILABLE
        self.data_file.save(update_fields=["availability_status"])
        transition_url = (
            f"{CATALOG_PREFIX}/assets/{self.asset.asset_code}/transitions/"
        )
        viewer, viewer_csrf = self.client_for(self.viewer)
        denied = viewer.post(
            transition_url,
            {"action": "submit"},
            format="json",
            HTTP_X_CSRFTOKEN=viewer_csrf,
        )
        self.assertEqual(denied.status_code, 404)

        contributor, contributor_csrf = self.client_for(self.contributor)
        denied = contributor.post(
            transition_url,
            {"action": "submit"},
            format="json",
            HTTP_X_CSRFTOKEN=contributor_csrf,
        )
        self.assertEqual(denied.status_code, 404)

        owner, owner_csrf = self.client_for(self.owner)
        submitted = owner.post(
            transition_url,
            {"action": "submit"},
            format="json",
            HTTP_X_CSRFTOKEN=owner_csrf,
        )
        self.assertEqual(submitted.status_code, 200, submitted.content)
        self.assertEqual(submitted.json()["status"], "submitted")
        self.assertIn("approve", submitted.json()["available_actions"])

        repeated = owner.post(
            transition_url,
            {"action": "submit"},
            format="json",
            HTTP_X_CSRFTOKEN=owner_csrf,
        )
        self.assertEqual(repeated.status_code, 409)
        self.assertEqual(repeated.json()["error"]["code"], "state_conflict")
