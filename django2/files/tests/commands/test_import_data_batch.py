import hashlib
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from files.models import AssetFileMembership, DataAsset, DataFile, Project


class ImportDataBatchTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="batch-owner")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "metadata").mkdir()
        (self.root / "files").mkdir()
        (self.root / "batch.yaml").write_text(
            "batch_id: batch-001\nsource: test\nsource_version: 1\n",
            encoding="utf-8",
        )

    def write_tsv(self, name, headers, *rows):
        text = "\t".join(headers) + "\n"
        text += "".join("\t".join(row) + "\n" for row in rows)
        (self.root / "metadata" / f"{name}.tsv").write_text(text, encoding="utf-8")

    def valid_batch(self):
        physical = self.root / "files" / "reference.fa"
        physical.write_bytes(b">chr1\nATGC\n")
        sha = hashlib.sha256(physical.read_bytes()).hexdigest()
        self.write_tsv("projects", ["project_code", "project_name", "description"], ["P1", "Project 1", ""])
        self.write_tsv("files", ["file_key", "relative_path", "sha256", "md5", "description"], ["F1", "reference.fa", sha, "", ""])
        self.write_tsv(
            "assets",
            ["asset_code", "project_code", "data_type_key", "profile_key", "name", "version", "visibility", "description", "metadata_json"],
            ["A1", "P1", "sequence", "reference_genome", "Reference", "1", "private", "", '{"assembly_method":"test"}'],
        )
        self.write_tsv("asset_files", ["asset_code", "file_key", "file_role", "position", "is_primary"], ["A1", "F1", "genome_fasta", "0", "true"])
        return physical

    def run_batch(self, mode="dry_run", username=None):
        return call_command(
            "import_data_batch",
            batch_dir=self.root,
            username=username or self.owner.username,
            **{mode: True},
        )

    def test_dry_run_uses_full_validation_and_leaves_database_empty(self):
        self.valid_batch()
        self.run_batch()
        self.assertFalse(Project.objects.filter(project_code="P1").exists())
        self.assertFalse(DataAsset.objects.exists())
        self.assertFalse(DataFile.objects.exists())
        self.assertIn("ready_to_import: YES", (self.root / "reports" / "batch_summary.txt").read_text(encoding="utf-8"))

    def test_apply_is_idempotent_and_writes_only_new_membership(self):
        physical = self.valid_batch()
        self.run_batch("apply")
        first_plan = (self.root / "reports" / "batch_plan.tsv").read_text(encoding="utf-8")
        self.assertIn("asset_files\t1\t1\t0", first_plan)
        self.run_batch("apply")
        asset = DataAsset.objects.get(asset_code="A1")
        member = AssetFileMembership.objects.get(asset=asset)
        self.assertEqual(member.data_file.file_path, str(physical.resolve()))
        self.assertEqual(DataAsset.objects.count(), 1)
        self.assertEqual(DataFile.objects.count(), 1)
        self.assertEqual(AssetFileMembership.objects.count(), 1)

    def test_checksum_failure_rolls_back_whole_batch(self):
        self.valid_batch()
        path = self.root / "metadata" / "files.tsv"
        path.write_text(path.read_text(encoding="utf-8").replace(hashlib.sha256((self.root / "files" / "reference.fa").read_bytes()).hexdigest(), "0" * 64), encoding="utf-8")
        with self.assertRaises(CommandError):
            self.run_batch("apply")
        self.assertFalse(Project.objects.filter(project_code="P1").exists())
        self.assertFalse(DataFile.objects.exists())

    def test_relative_path_escape_is_rejected(self):
        self.valid_batch()
        path = self.root / "metadata" / "files.tsv"
        path.write_text(path.read_text(encoding="utf-8").replace("reference.fa", "../reference.fa"), encoding="utf-8")
        with self.assertRaises(CommandError):
            self.run_batch()
        self.assertIn("escapes", (self.root / "reports" / "batch_errors.tsv").read_text(encoding="utf-8"))

    def test_existing_asset_content_conflict_rolls_back(self):
        self.valid_batch()
        self.run_batch("apply")
        path = self.root / "metadata" / "assets.tsv"
        path.write_text(path.read_text(encoding="utf-8").replace("Reference\t1", "Changed\t1"), encoding="utf-8")
        with self.assertRaises(CommandError):
            self.run_batch("apply")
        asset = DataAsset.objects.get(asset_code="A1")
        self.assertEqual(asset.name, "Reference")
        self.assertIn("existing content differs", (self.root / "reports" / "batch_conflicts.tsv").read_text(encoding="utf-8"))

    def test_runtime_does_not_query_legacy_business_tables(self):
        self.valid_batch()
        with CaptureQueriesContext(connection) as captured:
            self.run_batch("apply")
        sql = "\n".join(query["sql"].lower() for query in captured.captured_queries)
        forbidden = ('"dataset"', '"file_relation"', '"accession"', '"sample"', '"assembly"', '"annotation"')
        for table in forbidden:
            self.assertNotIn(table, sql)

    def test_duplicate_asset_code_and_orphan_membership_are_rejected(self):
        self.valid_batch()
        assets = self.root / "metadata" / "assets.tsv"
        lines = assets.read_text(encoding="utf-8").splitlines()
        assets.write_text("\n".join([*lines, lines[1]]) + "\n", encoding="utf-8")
        with self.assertRaises(CommandError):
            self.run_batch()
        assets.write_text("\n".join(lines) + "\n", encoding="utf-8")
        memberships = self.root / "metadata" / "asset_files.tsv"
        memberships.write_text(
            memberships.read_text(encoding="utf-8").replace("A1\tF1", "MISSING\tF1"),
            encoding="utf-8",
        )
        with self.assertRaises(CommandError):
            self.run_batch()

    def test_unauthorized_actor_cannot_reuse_existing_asset(self):
        self.valid_batch()
        self.run_batch("apply")
        outsider = get_user_model().objects.create_user(username="batch-outsider")
        with self.assertRaises(CommandError):
            self.run_batch("apply", username=outsider.username)
        self.assertIn(
            "not allowed to reuse",
            (self.root / "reports" / "batch_conflicts.tsv").read_text(encoding="utf-8"),
        )

    def test_cross_project_context_relation_rolls_back_everything(self):
        self.write_tsv(
            "projects",
            ["project_code", "project_name", "description"],
            ["P1", "One", ""],
            ["P2", "Two", ""],
        )
        self.write_tsv(
            "contexts",
            ["context_code", "project_code", "context_type_key", "profile_key", "name", "description", "metadata_json"],
            ["S1", "P1", "sample", "basic_sample", "", "", "{}"],
            ["SUB1", "P2", "subject", "basic_subject", "", "", "{}"],
        )
        self.write_tsv(
            "context_relations",
            ["source_context_code", "relation_type", "target_context_code"],
            ["S1", "collected_from", "SUB1"],
        )
        with self.assertRaises(CommandError):
            self.run_batch("apply")
        self.assertFalse(Project.objects.filter(project_code__in=["P1", "P2"]).exists())

    def test_late_external_identifier_failure_rolls_back_asset_and_file(self):
        self.valid_batch()
        self.write_tsv(
            "external_identifiers",
            ["target_kind", "target_code", "namespace_key", "display_value"],
            ["data_asset", "A1", "unknown_namespace", "X1"],
        )
        with self.assertRaises(CommandError):
            self.run_batch("apply")
        self.assertFalse(Project.objects.filter(project_code="P1").exists())
        self.assertFalse(DataAsset.objects.exists())
        self.assertFalse(DataFile.objects.exists())

    def test_external_identifier_namespace_rejects_wrong_asset_profile(self):
        self.valid_batch()
        self.write_tsv(
            "external_identifiers",
            ["target_kind", "target_code", "namespace_key", "display_value"],
            ["data_asset", "A1", "sra_run", "SRR123456"],
        )

        with self.assertRaises(CommandError):
            self.run_batch("apply")

        self.assertFalse(Project.objects.filter(project_code="P1").exists())
        self.assertFalse(DataAsset.objects.exists())
        self.assertFalse(DataFile.objects.exists())
        self.assertIn(
            "does not allow this DataAsset Profile",
            (self.root / "reports" / "batch_errors.tsv").read_text(encoding="utf-8"),
        )
