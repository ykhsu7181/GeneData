from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from files.models import ContextEntity, CoreAuditEvent, DataAsset, DataFile, ExternalIdentifier
from files.services.context_query_service import query_contexts
from files.services.context_service import create_context, create_context_relation
from files.services.data_asset_service import AssetFileInput, create_data_asset
from files.services.external_identifier_service import (
    ExternalIdentifierConflict, add_external_identifier, remove_external_identifier,
)
from files.services.project_service import add_project_member, create_project


PREFIX = "/gd/api/catalog"


class Phase4GateBContextIdentifierApiTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="context-api-owner")
        self.manager = users.create_user(username="context-api-manager")
        self.contributor = users.create_user(username="context-api-contributor")
        self.viewer = users.create_user(username="context-api-viewer")
        self.outsider = users.create_user(username="context-api-outsider")
        self.project = create_project(creator=self.owner, project_code="CTX_API")
        for user, role in ((self.manager, "manager"), (self.contributor, "contributor"), (self.viewer, "viewer")):
            add_project_member(project=self.project, actor=self.owner, user=user, role=role, reason="test")
        self.context = self.make_context("SAMPLE")
        self.own_context = self.make_context("OWN_SAMPLE", actor=self.contributor)
        self.subject = self.make_context("SUBJECT", kind="subject", profile="basic_subject")
        self.other_project = create_project(creator=self.outsider, project_code="OTHER_CTX_API")
        self.hidden = create_context(
            context_code="HIDDEN_SUBJECT", project=self.other_project, actor=self.outsider,
            context_type_key="subject", profile_key="basic_subject",
        )
        file = DataFile.objects.create(
            file_code="CTX_API_FILE", file_name="reads.fastq", file_path="/not-used/reads.fastq",
            file_size=1, sha256="a" * 64,
        )
        self.asset = create_data_asset(
            asset_code="CTX_API_ASSET", project=self.project, created_by=self.owner,
            data_type_key="sequence", profile_key="raw_read_collection",
            file_memberships=[AssetFileInput(file, "read_fastq")],
        )
        self.client, self.csrf = self.client_for(self.owner)

    def make_context(self, code, *, actor=None, kind="sample", profile="basic_sample"):
        return create_context(
            context_code=code, project=self.project, actor=actor or self.owner,
            context_type_key=kind, profile_key=profile,
        )

    def client_for(self, user):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(user)
        client.get(f"{PREFIX}/session/")
        return client, client.cookies["csrftoken"].value

    def detail(self, context=None):
        return self.client.get(f"{PREFIX}/contexts/{(context or self.context).context_code}/").json()

    def write(self, method, path, data, *, client=None, csrf=None):
        return getattr(client or self.client, method)(
            path, data, format="json", HTTP_X_CSRFTOKEN=csrf or self.csrf,
        )

    def test_list_requires_project_and_authorizes_before_count_and_filter(self):
        self.assertEqual(self.client.get(f"{PREFIX}/contexts/").status_code, 400)
        for code in ("OTHER_CTX_API", "MISSING"):
            response = self.client.get(f"{PREFIX}/contexts/", {"project_code": code})
            self.assertEqual(response.status_code, 404)
        response = self.client.get(f"{PREFIX}/contexts/", {
            "project_code": "CTX_API", "context_type_key": "sample", "limit": 1, "offset": 1,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 2)
        self.assertEqual(len(response.json()["items"]), 1)
        self.assertNotIn("metadata", response.json()["items"][0])
        for params in ({"limit": 201}, {"offset": -1}, {"status": "released"}, {"q": "secret"}):
            self.assertEqual(self.client.get(f"{PREFIX}/contexts/", {"project_code": "CTX_API", **params}).status_code, 400)

    def test_anonymous_outsider_and_inactive_have_uniform_hidden_detail(self):
        inactive = get_user_model().objects.create_user(username="inactive-context", is_active=False)
        for user in (None, self.outsider, inactive):
            client = APIClient()
            if user:
                client.force_authenticate(user)
            hidden = client.get(f"{PREFIX}/contexts/SAMPLE/")
            missing = client.get(f"{PREFIX}/contexts/MISSING/")
            self.assertEqual(hidden.status_code, 404)
            self.assertEqual(hidden.json(), missing.json())
            self.assertEqual(client.get(f"{PREFIX}/contexts/", {"project_code": "CTX_API"}).status_code, 404)

    def test_member_projection_and_related_node_authorization(self):
        create_context_relation(source_context=self.context, target_context=self.subject,
                                relation_type="collected_from", actor=self.owner)
        # Simulate corrupted historical ownership; projection must still check each node.
        ContextEntity.objects.filter(pk=self.subject.pk).update(project=self.other_project)
        body = self.detail()
        self.assertEqual(body["relations"], [])
        self.assertEqual(body["available_actions"], ["activate"])
        for field in ("schema_digest", "normalized_value", "file_path", "created_by", "id"):
            self.assertNotIn(field, body)

    def test_list_query_count_is_bounded(self):
        with CaptureQueriesContext(connection) as first:
            query_contexts(project_code="CTX_API", user=self.owner)
        for index in range(10):
            self.make_context(f"MORE_{index}")
        with CaptureQueriesContext(connection) as second:
            query_contexts(project_code="CTX_API", user=self.owner)
        self.assertEqual(len(first), len(second))
        self.assertLessEqual(len(second), 4)

    def test_draft_update_digest_conflict_and_audit(self):
        digest = self.detail()["content_digest"]
        path = f"{PREFIX}/contexts/SAMPLE/draft/"
        result = self.write("patch", path, {"content_digest": digest, "name": "renamed"})
        self.assertEqual(result.status_code, 200)
        self.assertNotEqual(result.json()["content_digest"], digest)
        count = CoreAuditEvent.objects.count()
        result = self.write("patch", path, {"content_digest": digest, "name": "stale"})
        self.assertEqual(result.status_code, 409)
        self.assertEqual(result.json()["error"]["code"], "content_conflict")
        self.assertEqual(CoreAuditEvent.objects.count(), count)
        self.context.refresh_from_db()
        self.assertEqual(self.context.name, "renamed")

    def test_draft_role_ownership_and_csrf(self):
        path = f"{PREFIX}/contexts/SAMPLE/draft/"
        data = {"content_digest": self.detail()["content_digest"], "name": "denied"}
        self.assertEqual(self.client.patch(path, data, format="json").status_code, 403)
        for user in (self.viewer, self.contributor):
            client, csrf = self.client_for(user)
            self.assertEqual(self.write("patch", path, data, client=client, csrf=csrf).status_code, 403)
        client, csrf = self.client_for(self.contributor)
        data["content_digest"] = self.detail(self.own_context)["content_digest"]
        self.assertEqual(self.write("patch", f"{PREFIX}/contexts/OWN_SAMPLE/draft/", data,
                                    client=client, csrf=csrf).status_code, 200)

    def test_draft_rejects_unknown_fields_null_non_object_and_invalid_metadata(self):
        path = f"{PREFIX}/contexts/SAMPLE/draft/"
        for data in ([], "bad", {"project_code": "OTHER"}, {"profile_key": "other"}, {"metadata": []}, {"metadata": None}):
            payload = {"content_digest": self.detail()["content_digest"], **data} if isinstance(data, dict) else data
            self.assertEqual(self.write("patch", path, payload).status_code, 400)

    def test_relation_update_is_atomic_validated_and_single_audit(self):
        path = f"{PREFIX}/contexts/SAMPLE/draft/"
        relation = {"target_context_code": "SUBJECT", "relation_type": "collected_from"}
        before = CoreAuditEvent.objects.count()
        response = self.write("patch", path, {"content_digest": self.detail()["content_digest"], "relations": [relation]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CoreAuditEvent.objects.count(), before + 1)
        for relations in (
            [{**relation, "target_context_code": "HIDDEN_SUBJECT"}],
            [{**relation, "target_context_code": "MISSING"}],
            [{**relation, "target_context_code": "SAMPLE"}],
            [relation, relation], [{**relation, "relation_type": "unknown"}],
        ):
            before = CoreAuditEvent.objects.count()
            response = self.write("patch", path, {
                "content_digest": self.detail()["content_digest"], "name": "must rollback", "relations": relations,
            })
            self.assertEqual(response.status_code, 400)
            self.assertEqual(CoreAuditEvent.objects.count(), before)
            self.context.refresh_from_db()
            self.assertEqual(self.context.name, "")
            self.assertEqual(self.context.outgoing_context_relations.count(), 1)
        self.assertEqual(self.write("patch", path, {
            "content_digest": self.detail()["content_digest"], "relations": [],
        }).status_code, 200)

    def test_transitions_permissions_reason_state_and_frozen_edit(self):
        path = f"{PREFIX}/contexts/SAMPLE/transitions/"
        for user in (self.viewer, self.contributor):
            client, csrf = self.client_for(user)
            self.assertEqual(self.write("post", path, {"action": "activate"}, client=client, csrf=csrf).status_code, 403)
        self.assertEqual(self.client.post(path, {"action": "activate"}, format="json").status_code, 403)
        client, csrf = self.client_for(self.manager)
        self.assertEqual(self.write("post", path, {"action": "activate"}, client=client, csrf=csrf).status_code, 200)
        self.assertEqual(self.write("post", path, {"action": "activate"}).status_code, 409)
        self.assertEqual(self.write("post", path, {"action": "archive"}).status_code, 400)
        self.assertEqual(self.write("patch", f"{PREFIX}/contexts/SAMPLE/draft/", {
            "content_digest": self.detail()["content_digest"], "name": "frozen",
        }).status_code, 409)
        self.assertEqual(self.write("post", path, {"action": "archive", "reason": "retired"}).status_code, 200)

    def test_identifiers_add_delete_safe_response_digest_and_target_binding(self):
        digest = self.detail()["content_digest"]
        for path, namespace, value in (
            (f"{PREFIX}/contexts/SAMPLE/external-identifiers/", "biosample", "SAMN12345"),
            (f"{PREFIX}/assets/CTX_API_ASSET/external-identifiers/", "sra_run", "SRR12345"),
        ):
            before = CoreAuditEvent.objects.count()
            response = self.write("post", path, {"namespace_key": namespace, "value": value})
            self.assertEqual(response.status_code, 201, response.content)
            body = response.json()
            self.assertEqual(set(body), {"identifier_id", "namespace_key", "display_value", "resolver_url", "created_at"})
            self.assertTrue(body["resolver_url"].startswith("https://"))
            self.assertEqual(CoreAuditEvent.objects.count(), before + 1)
            wrong = f"{PREFIX}/contexts/OWN_SAMPLE/external-identifiers/{body['identifier_id']}/"
            self.assertEqual(self.write("delete", wrong, {}).status_code, 404)
            self.assertTrue(ExternalIdentifier.objects.filter(pk=body["identifier_id"]).exists())
            if namespace == "biosample":
                self.assertNotEqual(digest, self.detail()["content_digest"])
            delete_path = f"{path}{body['identifier_id']}/"
            self.assertEqual(self.write("delete", delete_path, {}).status_code, 204)
            self.assertEqual(self.write("delete", delete_path, {}).status_code, 404)

    def test_identifier_namespace_duplicate_permission_lifecycle_and_csrf(self):
        path = f"{PREFIX}/contexts/SAMPLE/external-identifiers/"
        payload = {"namespace_key": "biosample", "value": "SAMN12345"}
        self.assertEqual(self.client.post(path, payload, format="json").status_code, 403)
        for user in (self.viewer, self.contributor, self.outsider):
            client, csrf = self.client_for(user)
            expected = 404 if user == self.outsider else 403
            self.assertEqual(self.write("post", path, payload, client=client, csrf=csrf).status_code, expected)
        self.assertEqual(self.write("post", path, {"namespace_key": "sra_run", "value": "SRR123"}).status_code, 400)
        self.assertEqual(self.write("post", path, {**payload, "value": "invalid"}).status_code, 400)
        response = self.write("post", path, payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.write("post", path, payload).status_code, 409)
        delete_path = f"{path}{response.json()['identifier_id']}/"
        self.assertEqual(self.client.delete(delete_path, {}, format="json").status_code, 403)
        ContextEntity.objects.filter(pk=self.context.pk).update(status="active")
        self.assertEqual(self.write("post", path, {**payload, "value": "SAMN999"}).status_code, 403)
        self.assertEqual(self.write("delete", delete_path, {}).status_code, 403)

    def test_deleted_identifier_race_is_service_conflict(self):
        identifier = add_external_identifier(context=self.context, actor=self.owner,
                                             namespace_key="biosample", display_value="SAMN777")
        ExternalIdentifier.objects.filter(pk=identifier.pk).delete()
        with self.assertRaises(ExternalIdentifierConflict):
            remove_external_identifier(identifier=identifier, actor=self.owner)

    def test_identifier_change_invalidates_context_draft_digest(self):
        digest = self.detail()["content_digest"]
        path = f"{PREFIX}/contexts/SAMPLE/external-identifiers/"
        response = self.write("post", path, {"namespace_key": "biosample", "value": "SAMN123"})
        self.assertEqual(response.status_code, 201)
        result = self.write("patch", f"{PREFIX}/contexts/SAMPLE/draft/", {
            "content_digest": digest, "name": "stale",
        })
        self.assertEqual(result.status_code, 409)
        self.assertEqual(result.json()["error"]["code"], "content_conflict")

    def test_identifier_asset_roles_and_frozen_target(self):
        path = f"{PREFIX}/assets/CTX_API_ASSET/external-identifiers/"
        payload = {"namespace_key": "sra_run", "value": "SRR123"}
        for user in (self.viewer, self.contributor, self.outsider):
            client, csrf = self.client_for(user)
            self.assertEqual(self.write("post", path, payload, client=client, csrf=csrf).status_code, 404)
        DataAsset.objects.filter(pk=self.asset.pk).update(visibility=DataAsset.VISIBILITY_INTERNAL)
        for user in (self.viewer, self.contributor, self.outsider):
            client, csrf = self.client_for(user)
            self.assertEqual(self.write("post", path, payload, client=client, csrf=csrf).status_code,
                             404 if user == self.outsider else 403)
        client, csrf = self.client_for(self.manager)
        response = self.write("post", path, payload, client=client, csrf=csrf)
        self.assertEqual(response.status_code, 201)
        DataAsset.objects.filter(pk=self.asset.pk).update(status="submitted")
        self.assertEqual(self.write("delete", f"{path}{response.json()['identifier_id']}/", {}).status_code, 403)

    def test_identifier_editor_cannot_discover_other_target_on_duplicate(self):
        hidden_sample = create_context(
            context_code="HIDDEN_SAMPLE", project=self.other_project, actor=self.outsider,
            context_type_key="sample", profile_key="basic_sample",
        )
        add_external_identifier(context=hidden_sample, actor=self.outsider,
                                namespace_key="biosample", display_value="SAMN888")
        path = f"{PREFIX}/contexts/SAMPLE/external-identifiers/"
        response = self.write("post", path, {"namespace_key": "biosample", "value": "SAMN888"})
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("HIDDEN", str(response.json()))
        self.assertNotIn("OTHER_CTX_API", str(response.json()))

    def test_identifier_http_method_and_json_contract(self):
        path = f"{PREFIX}/contexts/SAMPLE/external-identifiers/"
        self.assertEqual(self.write("delete", path, {}).status_code, 405)
        self.assertEqual(self.write("post", f"{path}1/", {}).status_code, 405)
        response = self.client.post(path, {"namespace_key": "biosample", "value": "SAMN123"},
                                    HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "validation_error")

    def test_identifier_failure_rolls_back_record_and_audit(self):
        count = CoreAuditEvent.objects.count()
        with patch("files.services.external_identifier_service._audit_target_change", side_effect=RuntimeError("test")):
            with self.assertRaises(RuntimeError):
                add_external_identifier(context=self.context, actor=self.owner,
                                        namespace_key="biosample", display_value="SAMN777")
        self.assertFalse(ExternalIdentifier.objects.exists())
        self.assertEqual(CoreAuditEvent.objects.count(), count)
