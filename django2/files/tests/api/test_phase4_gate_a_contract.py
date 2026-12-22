import json
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import Resolver404, resolve

from files.services.core_audit_service import compute_core_audit_digest
from files.services.core_content_snapshot import (
    asset_content_snapshot,
    context_content_snapshot,
)
from files.services.data_asset_registry_service import load_data_asset_registry


REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
CONTRACT_PATH = REPOSITORY_ROOT / "docs" / "contracts" / "GeneData_catalog_api_v1.json"

EXPECTED_ENDPOINTS = {
    ("GET", "/gd/api/catalog/session/"),
    ("POST", "/gd/api/catalog/session/login/"),
    ("POST", "/gd/api/catalog/session/logout/"),
    ("GET", "/gd/api/catalog/registry/asset-profiles/"),
    ("GET", "/gd/api/catalog/registry/context-profiles/"),
    ("GET", "/gd/api/catalog/registry/namespaces/"),
    ("GET", "/gd/api/catalog/registry/relations/"),
    ("GET", "/gd/api/catalog/projects/"),
    ("POST", "/gd/api/catalog/projects/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/members/"),
    ("POST", "/gd/api/catalog/projects/{project_code}/members/"),
    ("PATCH", "/gd/api/catalog/projects/{project_code}/members/{user_id}/"),
    ("DELETE", "/gd/api/catalog/projects/{project_code}/members/{user_id}/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/audit-events/"),
    ("GET", "/gd/api/catalog/assets/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/"),
    ("PATCH", "/gd/api/catalog/assets/{asset_code}/draft/"),
    ("POST", "/gd/api/catalog/assets/{asset_code}/transitions/"),
    ("POST", "/gd/api/catalog/assets/{asset_code}/external-identifiers/"),
    ("DELETE", "/gd/api/catalog/assets/{asset_code}/external-identifiers/{identifier_id}/"),
    ("GET,HEAD", "/gd/api/catalog/assets/{asset_code}/files/{file_code}/content/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/jbrowse/status/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/jbrowse/config/"),
    ("GET", "/gd/api/catalog/contexts/"),
    ("GET", "/gd/api/catalog/contexts/{context_code}/"),
    ("PATCH", "/gd/api/catalog/contexts/{context_code}/draft/"),
    ("POST", "/gd/api/catalog/contexts/{context_code}/transitions/"),
    ("POST", "/gd/api/catalog/contexts/{context_code}/external-identifiers/"),
    ("DELETE", "/gd/api/catalog/contexts/{context_code}/external-identifiers/{identifier_id}/"),
    ("GET", "/gd/api/catalog/reviews/"),
}

IMPLEMENTED_ENDPOINTS = {
    ("GET,HEAD", "/gd/api/catalog/assets/{asset_code}/files/{file_code}/content/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/jbrowse/status/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/jbrowse/config/"),
    ("GET", "/gd/api/catalog/reviews/"),
    ("POST", "/gd/api/catalog/assets/{asset_code}/external-identifiers/"),
    ("DELETE", "/gd/api/catalog/assets/{asset_code}/external-identifiers/{identifier_id}/"),
    ("GET", "/gd/api/catalog/contexts/"),
    ("GET", "/gd/api/catalog/contexts/{context_code}/"),
    ("PATCH", "/gd/api/catalog/contexts/{context_code}/draft/"),
    ("POST", "/gd/api/catalog/contexts/{context_code}/transitions/"),
    ("POST", "/gd/api/catalog/contexts/{context_code}/external-identifiers/"),
    ("DELETE", "/gd/api/catalog/contexts/{context_code}/external-identifiers/{identifier_id}/"),
    ("GET", "/gd/api/catalog/session/"),
    ("POST", "/gd/api/catalog/session/login/"),
    ("POST", "/gd/api/catalog/session/logout/"),
    ("GET", "/gd/api/catalog/registry/asset-profiles/"),
    ("GET", "/gd/api/catalog/registry/context-profiles/"),
    ("GET", "/gd/api/catalog/registry/namespaces/"),
    ("GET", "/gd/api/catalog/registry/relations/"),
    ("GET", "/gd/api/catalog/projects/"),
    ("POST", "/gd/api/catalog/projects/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/members/"),
    ("POST", "/gd/api/catalog/projects/{project_code}/members/"),
    ("PATCH", "/gd/api/catalog/projects/{project_code}/members/{user_id}/"),
    ("DELETE", "/gd/api/catalog/projects/{project_code}/members/{user_id}/"),
    ("GET", "/gd/api/catalog/projects/{project_code}/audit-events/"),
    ("GET", "/gd/api/catalog/assets/"),
    ("GET", "/gd/api/catalog/assets/{asset_code}/"),
    ("PATCH", "/gd/api/catalog/assets/{asset_code}/draft/"),
    ("POST", "/gd/api/catalog/assets/{asset_code}/transitions/"),
}


class _RelatedRows:
    def __init__(self, rows):
        self.rows = tuple(rows)

    def order_by(self, *fields):
        return self

    def values_list(self, *fields):
        return list(self.rows)


class Phase4GateAContractTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    def test_contract_has_exact_approved_endpoint_surface(self):
        actual = {
            (endpoint["method"], endpoint["path"])
            for endpoint in self.contract["endpoints"]
        }
        self.assertEqual(len(self.contract["endpoints"]), 31)
        self.assertEqual(actual, EXPECTED_ENDPOINTS)

    def test_contract_tracks_the_implemented_gate_b_batches(self):
        self.assertEqual(
            self.contract["status"], "gate-b-all-endpoints-implemented"
        )
        implemented = {
            (endpoint["method"], endpoint["path"])
            for endpoint in self.contract["endpoints"]
            if endpoint["implemented"]
        }
        self.assertEqual(implemented, IMPLEMENTED_ENDPOINTS)

        for endpoint in self.contract["endpoints"]:
            path = endpoint["path"].format(
                project_code="PROJECT", asset_code="ASSET", context_code="CONTEXT",
                file_code="FILE", user_id=1, identifier_id=1,
            )
            with self.subTest(path=path):
                if endpoint["implemented"]:
                    match = resolve(path)
                    for method in endpoint["method"].split(","):
                        self.assertTrue(hasattr(match.func.view_class, method.lower()))
                else:
                    with self.assertRaises(Resolver404):
                        resolve(path)

    def test_unsafe_methods_require_csrf_and_a_service_boundary(self):
        allowed_service_states = {
            "framework",
            "existing",
            "extend_existing",
            "gate_b_new",
        }
        for endpoint in self.contract["endpoints"]:
            with self.subTest(method=endpoint["method"], path=endpoint["path"]):
                methods = set(endpoint["method"].split(","))
                if methods & {"POST", "PATCH", "PUT", "DELETE"}:
                    self.assertTrue(endpoint["csrf"])
                self.assertTrue(endpoint["service"])
                self.assertIn(endpoint["service_status"], allowed_service_states)

    def test_public_contract_does_not_project_forbidden_fields(self):
        forbidden = set(self.contract["forbidden_response_fields"])
        for endpoint in self.contract["endpoints"]:
            with self.subTest(path=endpoint["path"]):
                self.assertFalse(forbidden & set(endpoint["response_fields"]))

    def test_anonymous_asset_projection_hides_project_identity(self):
        rules = self.contract["projection_rules"]
        self.assertIn("project_code", rules["anonymous_asset_omits"])
        self.assertEqual(rules["anonymous_metadata"], "profile-public-fields-only")
        self.assertEqual(rules["anonymous_context"], "profile-public-fields-only")
        self.assertEqual(rules["unauthorized_object"], "404-not-found")

    def test_current_profile_schemas_do_not_declare_forbidden_fields(self):
        forbidden = set(self.contract["forbidden_response_fields"])
        registry = load_data_asset_registry()
        schemas = [
            registry.resolve_current_asset_profile(*key).metadata_schema
            for key in registry.profile_keys
        ]
        schemas.extend(
            registry.resolve_current_context_profile(*key).metadata_schema
            for key in registry.context_profile_keys
        )

        def nested_keys(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    yield key
                    yield from nested_keys(child)
            elif isinstance(value, list):
                for child in value:
                    yield from nested_keys(child)

        for schema in schemas:
            self.assertFalse(forbidden & set(nested_keys(schema)))

    def test_draft_updates_require_content_digest(self):
        patch_endpoints = {
            endpoint["path"]: endpoint
            for endpoint in self.contract["endpoints"]
            if endpoint["method"] == "PATCH" and endpoint["path"].endswith("/draft/")
        }
        self.assertEqual(
            set(patch_endpoints),
            {
                "/gd/api/catalog/assets/{asset_code}/draft/",
                "/gd/api/catalog/contexts/{context_code}/draft/",
            },
        )
        for endpoint in patch_endpoints.values():
            self.assertIn("content_digest", endpoint["request_fields"])
            self.assertIn("content_digest", endpoint["response_fields"])

    def test_no_unimplemented_new_query_service_gap_remains(self):
        planned = {
            endpoint["service"].rsplit(".", 1)[0]
            for endpoint in self.contract["endpoints"]
            if endpoint["service_status"] == "gate_b_new"
        }
        self.assertEqual(
            planned,
            set(),
        )

    def test_all_services_marked_existing_are_importable(self):
        for endpoint in self.contract["endpoints"]:
            if endpoint["service_status"] != "existing":
                continue
            with self.subTest(path=endpoint["path"]):
                for service_name in endpoint["service"].split("+"):
                    module_name, attribute = service_name.rsplit(".", 1)
                    module = import_module(module_name)
                    self.assertTrue(callable(getattr(module, attribute)))

    def test_content_digest_is_stable_and_changes_with_asset_content(self):
        asset = SimpleNamespace(
            asset_code="DA-GATE-A-1",
            data_type_key="sequence_reads",
            profile_key="short_reads",
            schema_version="1",
            schema_digest="a" * 64,
            name="reads",
            version="1",
            visibility="private",
            description="gate a",
            metadata={"platform": "Illumina", "paired": True},
            file_memberships=_RelatedRows([(1, "reads", 0, True)]),
            outgoing_asset_relations=_RelatedRows([]),
            context_links=_RelatedRows([("source_sample", 2, 0)]),
            external_identifiers=_RelatedRows([("sra_run", "SRR9000001")]),
        )
        first = compute_core_audit_digest(asset_content_snapshot(asset))
        second = compute_core_audit_digest(asset_content_snapshot(asset))
        asset.name = "renamed reads"
        changed = compute_core_audit_digest(asset_content_snapshot(asset))

        self.assertEqual(first, second)
        self.assertNotEqual(first, changed)
        self.assertEqual(len(first), 64)

    def test_content_digest_is_stable_and_changes_with_context_content(self):
        context = SimpleNamespace(
            context_code="CTX-GATE-A-1",
            context_type_key="material",
            profile_key="basic_material",
            schema_version="1",
            schema_digest="b" * 64,
            name="sample one",
            description="gate a",
            metadata={"organism": "Oryza sativa"},
            outgoing_context_relations=_RelatedRows([]),
            external_identifiers=_RelatedRows([("biosample", "SAMN90000001")]),
        )
        first = compute_core_audit_digest(context_content_snapshot(context))
        second = compute_core_audit_digest(context_content_snapshot(context))
        context.metadata = {"organism": "Arabidopsis thaliana"}
        changed = compute_core_audit_digest(context_content_snapshot(context))

        self.assertEqual(first, second)
        self.assertNotEqual(first, changed)
        self.assertEqual(len(first), 64)
