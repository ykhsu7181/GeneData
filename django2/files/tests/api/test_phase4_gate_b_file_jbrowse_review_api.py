import gzip
import hashlib
import os
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from files.models import (
    AssetFileMembership, CoreAuditEvent, DataAsset, DataAssetRelation,
    DataFile, Project, ProjectMembership,
)
from files.services.data_asset_registry_service import load_data_asset_registry


PREFIX = "/gd/api/catalog"


class Phase4GateBFileJBrowseReviewApiTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        roots = {"test": {"path": str(self.root), "internal_uri": "/_protected_test/"}}
        settings_override = override_settings(GENEDATA_PROTECTED_FILE_ROOTS=roots)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        users = get_user_model().objects
        self.owner = users.create_user(username="last-batch-owner")
        self.manager = users.create_user(username="last-batch-manager")
        self.contributor = users.create_user(username="last-batch-contributor")
        self.viewer = users.create_user(username="last-batch-viewer")
        self.inactive = users.create_user(username="last-batch-inactive", is_active=False)
        self.outsider = users.create_user(username="last-batch-outsider")
        self.project = Project.objects.create(project_code="LAST_BATCH")
        for user, role in (
            (self.owner, ProjectMembership.ROLE_OWNER),
            (self.manager, ProjectMembership.ROLE_MANAGER),
            (self.contributor, ProjectMembership.ROLE_CONTRIBUTOR),
            (self.viewer, ProjectMembership.ROLE_VIEWER),
            (self.inactive, ProjectMembership.ROLE_CONTRIBUTOR),
        ):
            ProjectMembership.objects.create(
                project=self.project, user=user, role=role, created_by=self.owner,
            )
        self.other_project = Project.objects.create(project_code="HIDDEN_BATCH")
        ProjectMembership.objects.create(
            project=self.other_project, user=self.outsider,
            role=ProjectMembership.ROLE_OWNER, created_by=self.outsider,
        )

        registry = load_data_asset_registry()
        reference_profile = registry.resolve_current_asset_profile(
            "sequence", "reference_genome"
        )
        annotation_profile = registry.resolve_current_asset_profile(
            "feature", "genome_annotation"
        )
        self.reference = self._asset(
            "LAST_REF", reference_profile, self.project, self.owner,
            status=DataAsset.STATUS_RELEASED, visibility=DataAsset.VISIBILITY_PUBLIC,
        )
        self.annotation = self._asset(
            "LAST_ANN", annotation_profile, self.project, self.owner,
            status=DataAsset.STATUS_RELEASED, visibility=DataAsset.VISIBILITY_PUBLIC,
        )
        self.hidden = self._asset(
            "HIDDEN_REF", reference_profile, self.other_project, self.outsider,
        )
        rule = registry.resolve_current_relation("uses_reference")
        DataAssetRelation.objects.create(
            source_asset=self.annotation, target_asset=self.reference,
            relation_type=rule.key, relation_rule_version=rule.version,
            relation_rule_digest=rule.digest, created_by=self.owner,
        )

        fasta = self._member(
            self.reference, "genome_fasta", "last-reference.fa",
            b">chr1\nACGTACGTACGT\n",
        )
        fai = self._member(
            self.reference, "fasta_index", "last-reference.fa.fai",
            b"chr1\t12\t6\t12\t13\n",
        )
        gff_path = self.root / "last-annotation.gff3.gz"
        with gzip.open(gff_path, "wt", encoding="utf-8", newline="\n") as handle:
            handle.write("##gff-version 3\nchr1\ttest\tgene\t2\t4\t.\t+\t.\tID=g1\n")
        gff = self._member_path(self.annotation, "annotation_gff", gff_path)
        tbi = self._member(
            self.annotation, "tabix_index", "last-annotation.gff3.gz.tbi", b"index"
        )
        base = 1_700_000_000
        for item in (fasta, gff):
            os.utime(item.file_path, (base, base))
        for item in (fai, tbi):
            os.utime(item.file_path, (base + 10, base + 10))
        self.fasta = fasta
        self.hidden_file = self._member(
            self.hidden, "genome_fasta", "hidden-reference.fa", b">hidden\nAA\n"
        )

    def _asset(self, code, profile, project, creator, *, status=DataAsset.STATUS_DRAFT,
               visibility=DataAsset.VISIBILITY_PRIVATE):
        return DataAsset.objects.create(
            asset_code=code, project=project, created_by=creator,
            data_type_key=profile.data_type_key, profile_key=profile.profile_key,
            schema_version=profile.schema_version, schema_digest=profile.schema_digest,
            status=status, visibility=visibility,
            published_at=timezone.now() if status == DataAsset.STATUS_RELEASED else None,
        )

    def _member(self, asset, role, name, content):
        path = self.root / name
        path.write_bytes(content)
        return self._member_path(asset, role, path)

    def _member_path(self, asset, role, path):
        content = path.read_bytes()
        data_file = DataFile.objects.create(
            file_code=f"B4_{asset.asset_code}_{role}", file_name=path.name,
            file_path=str(path), file_size=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
            availability_status=DataFile.AVAILABILITY_AVAILABLE,
        )
        AssetFileMembership.objects.create(
            asset=asset, data_file=data_file, file_role=role, created_by=asset.created_by,
        )
        return data_file

    def _client(self, user=None):
        client = APIClient()
        if user:
            client.force_login(user)
        return client

    def test_content_get_and_head_use_same_authorization_and_internal_proxy_header(self):
        url = f"{PREFIX}/assets/{self.reference.asset_code}/files/{self.fasta.file_code}/content/"
        client = self._client()
        for response in (client.get(url), client.head(url)):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["X-Accel-Redirect"], "/_protected_test/last-reference.fa")
            self.assertEqual(response["Accept-Ranges"], "bytes")
            self.assertEqual(response.content, b"")
            self.assertNotIn("ETag", response)
            self.assertNotIn(str(self.root), str(response.items()))

        for method in (client.get, client.head):
            self.assertEqual(method(url.replace(self.reference.asset_code, "UNKNOWN")).status_code, 404)
            self.assertEqual(method(url.replace(self.fasta.file_code, self.hidden_file.file_code)).status_code, 404)
            self.assertEqual(method(
                f"{PREFIX}/assets/{self.hidden.asset_code}/files/{self.hidden_file.file_code}/content/"
            ).status_code, 404)

    def test_content_rejects_blocked_file_even_when_membership_is_visible(self):
        self.fasta.availability_status = DataFile.AVAILABILITY_BLOCKED
        self.fasta.save(update_fields=["availability_status", "updated_at"])
        url = f"{PREFIX}/assets/{self.reference.asset_code}/files/{self.fasta.file_code}/content/"
        self.assertEqual(self._client(self.owner).get(url).status_code, 404)

    def test_contributor_and_inactive_member_file_and_jbrowse_access(self):
        self.reference.visibility = DataAsset.VISIBILITY_INTERNAL
        self.reference.save(update_fields=["visibility", "updated_at"])
        file_url = f"{PREFIX}/assets/{self.reference.asset_code}/files/{self.fasta.file_code}/content/"
        status_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/status/"
        config_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/config/"

        contributor = self._client(self.contributor)
        inactive = self._client(self.inactive)
        for method in (contributor.get, contributor.head):
            self.assertEqual(method(file_url).status_code, 200)
        for method in (inactive.get, inactive.head):
            self.assertEqual(method(file_url).status_code, 404)
        self.assertEqual(contributor.get(status_url).json()["status"], "ready")
        self.assertIsNotNone(contributor.get(config_url).json()["config"])
        self.assertEqual(
            inactive.get(status_url).json(),
            {"status": "asset_unavailable", "ready": False},
        )
        self.assertEqual(
            inactive.get(config_url).json(),
            {"status": "asset_unavailable", "config": None},
        )

    def test_jbrowse_status_and_config_recheck_assets_and_files(self):
        status_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/status/"
        config_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/config/"
        client = self._client()
        ready = client.get(status_url)
        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready.json()["status"], "ready")
        self.assertTrue(ready.json()["ready"])
        response = client.get(config_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ready")
        config = str(response.json()["config"])
        self.assertIn("/gd/api/files/browser-assets/", config)
        self.assertNotIn(str(self.root), config)
        self.assertNotIn("file_path", config)

        hidden_status = f"{PREFIX}/assets/{self.hidden.asset_code}/jbrowse/status/"
        hidden_config = f"{PREFIX}/assets/{self.hidden.asset_code}/jbrowse/config/"
        self.assertEqual(client.get(hidden_status).status_code, 404)
        self.assertEqual(client.get(hidden_config).status_code, 404)
        self.assertEqual(self._client(self.outsider).get(hidden_status).status_code, 200)

        index = self.annotation.file_memberships.get(file_role="tabix_index").data_file
        index.availability_status = DataFile.AVAILABILITY_BLOCKED
        index.save(update_fields=["availability_status", "updated_at"])
        blocked = client.get(config_url)
        self.assertEqual(blocked.status_code, 200)
        self.assertIsNone(blocked.json()["config"])
        self.assertNotEqual(blocked.json()["status"], "ready")

    def test_jbrowse_does_not_reveal_an_inaccessible_reference_relation(self):
        status_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/status/"
        config_url = f"{PREFIX}/assets/{self.annotation.asset_code}/jbrowse/config/"
        client = self._client()

        self.reference.visibility = DataAsset.VISIBILITY_PRIVATE
        self.reference.save(update_fields=["visibility", "updated_at"])
        hidden_status = client.get(status_url)
        hidden_config = client.get(config_url)
        self.assertEqual(hidden_status.status_code, 200)
        self.assertEqual(hidden_status.json(), {"status": "asset_unavailable", "ready": False})
        self.assertEqual(hidden_config.json(), {"status": "asset_unavailable", "config": None})

        DataAssetRelation.objects.filter(source_asset=self.annotation).delete()
        self.assertEqual(client.get(status_url).json(), hidden_status.json())
        self.assertEqual(client.get(config_url).json(), hidden_config.json())

        self.reference.project = self.project
        self.reference.save(update_fields=["project", "updated_at"])
        rule = load_data_asset_registry().resolve_current_relation("uses_reference")
        DataAssetRelation.objects.create(
            source_asset=self.annotation, target_asset=self.reference,
            relation_type=rule.key, relation_rule_version=rule.version,
            relation_rule_digest=rule.digest, created_by=self.owner,
        )
        viewer = self._client(self.viewer)
        self.assertEqual(viewer.get(status_url).json(), hidden_status.json())
        self.assertEqual(viewer.get(config_url).json(), hidden_config.json())

    def test_review_queue_authorizes_before_filter_and_uses_latest_submission_event(self):
        profile = load_data_asset_registry().resolve_current_asset_profile(
            "sequence", "reference_genome"
        )
        submitted = self._asset(
            "REVIEW_SUBMITTED", profile, self.project, self.owner,
            status=DataAsset.STATUS_SUBMITTED,
        )
        approved = self._asset(
            "REVIEW_APPROVED", profile, self.project, self.owner,
            status=DataAsset.STATUS_APPROVED,
        )
        hidden = self._asset(
            "REVIEW_HIDDEN", profile, self.other_project, self.outsider,
            status=DataAsset.STATUS_SUBMITTED,
        )
        first_time = timezone.now()
        with patch("django.utils.timezone.now", return_value=first_time):
            first = CoreAuditEvent.objects.create(
                project=self.project, actor=self.owner, asset=submitted,
                event_type="asset_submitted", from_value="draft", to_value="submitted",
            )
        with patch("django.utils.timezone.now", return_value=first_time + timedelta(minutes=1)):
            latest = CoreAuditEvent.objects.create(
                project=self.project, actor=self.owner, asset=submitted,
                event_type="asset_submitted", from_value="draft", to_value="submitted",
            )
        CoreAuditEvent.objects.create(
            project=self.other_project, actor=self.outsider, asset=hidden,
            event_type="asset_submitted", from_value="draft", to_value="submitted",
        )
        self.assertGreater(latest.created_at, first.created_at)
        url = f"{PREFIX}/reviews/"
        for user in (self.owner, self.manager):
            body = self._client(user).get(url).json()
            self.assertEqual(body["total"], 2)
            items = {item["asset_code"]: item for item in body["items"]}
            self.assertNotIn(hidden.asset_code, items)
            self.assertEqual(items[submitted.asset_code]["submitted_at"], latest.created_at.isoformat().replace("+00:00", "Z"))
            self.assertIsNone(items[approved.asset_code]["submitted_at"])
            self.assertNotIn("metadata", str(items))
            self.assertEqual(self._client(user).get(url, {"status": "submitted"}).json()["total"], 1)
            page = self._client(user).get(url, {"limit": 1, "offset": 1}).json()
            self.assertEqual(page["total"], 2)
            self.assertEqual(len(page["items"]), 1)
            self.assertEqual(self._client(user).get(url, {"data_type_key": "missing"}).json()["total"], 0)
            self.assertEqual(self._client(user).get(url, {"project_code": self.other_project.project_code}).status_code, 404)
        self.assertEqual(self._client().get(url).status_code, 401)
        self.assertEqual(self._client(self.viewer).get(url).status_code, 403)
        self.assertEqual(self._client(self.contributor).get(url).status_code, 403)
        self.assertEqual(self._client(self.inactive).get(url).status_code, 401)
        self.assertEqual(self._client(self.outsider).get(url, {"project_code": self.project.project_code}).status_code, 404)
        self.assertEqual(self._client(self.owner).get(url, {"status": "released"}).status_code, 400)

        empty_project = Project.objects.create(project_code="EMPTY_REVIEW_PROJECT")
        ProjectMembership.objects.create(
            project=empty_project, user=self.owner,
            role=ProjectMembership.ROLE_OWNER, created_by=self.owner,
        )
        empty = self._client(self.owner).get(url, {"project_code": empty_project.project_code})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["total"], 0)
