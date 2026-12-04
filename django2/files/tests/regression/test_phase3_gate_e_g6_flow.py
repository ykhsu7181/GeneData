import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext

from files.models import (
    AssetContextLink,
    AssetFileMembership,
    ContextEntity,
    ContextRelation,
    CoreAuditEvent,
    DataAsset,
    DataAssetRelation,
    DataFile,
    ExternalIdentifier,
    Project,
    ProjectMembership,
)
from files.services.context_service import transition_context
from files.services.data_asset_access_service import (
    resolve_data_asset_access,
    resolve_data_asset_file_content_access,
)
from files.services.data_asset_query_service import query_data_assets
from files.services.data_asset_registry_service import (
    DEFAULT_REGISTRY_DIRECTORY,
    load_data_asset_registry,
)
from files.services.data_asset_service import (
    AssetFileInput,
    add_asset_relation,
    create_data_asset,
    transition_data_asset,
)
from files.services.datafile_integrity_service import verify_and_mark_datafile_available
from files.services.jbrowse_asset_service import resolve_jbrowse_reference_asset
from files.services.project_service import (
    add_project_member,
    change_project_member_role,
    remove_project_member,
)
from files.tests.g6_evidence import (
    G6EvidenceRecorder,
    RETIRED_TABLES,
    evidence_policy_violations,
    extract_sql_tables,
    retired_runtime_tables,
    runtime_table_rows,
)


REGISTRY_HASHES = {
    "asset_profiles.json": "eedc518309c0cc79b4a4d21c6936735e719195fd51f5c5b792d4ec792204adb8",
    "context_profiles.json": "476fb38ae6a9f3d2ea7a5b39f629338271ce775fb802170e4f7b3b5a73d42238",
    "namespace_registry.json": "f7bb683464cf2806c2a8b604a3c68cc1e66c41646554bcbb5802cc304d843220",
    "relation_registry.json": "2dfd3376186665fdd5b99802a80aa3a69e06439630cf947ba6f5a1fe5ee93718",
}

FILE_FIXTURES = {
    "g6_reference.fa": (
        b">chrG6\nACGTACGT\n",
        "6382ac7aa85a8cf833d04d6943105103c3b1e5050655c5f9393fd031f73234ef",
    ),
    "g6_reads.fastq": (
        b"@G6\nACGT\n+\nIIII\n",
        "b0c23ae6103d10a2853fe5834599f89ee9c094d1a7c0e30bdf8676a99c1e9fe7",
    ),
    "g6_table.tsv": (
        b"sample\tvalue\nS01\t1\n",
        "d38621fa6315c09f82f9a2db56be0c956c0bab4df2d40fa824b5b3d4f0f598f1",
    ),
    "g6_corrupt.tsv": (
        b"sample\tvalue\nS01\t1\n",
        "d38621fa6315c09f82f9a2db56be0c956c0bab4df2d40fa824b5b3d4f0f598f1",
    ),
}


class G6SqlExtractorTests(SimpleTestCase):
    def test_extracts_exact_identifiers_without_substring_false_positives(self):
        sql = (
            "SELECT * FROM `gene_manage_g6_flow`.`dataset` d "
            "JOIN annotation_feature a ON a.id=d.id; "
            "UPDATE data_asset SET name='sample'; INSERT INTO `project` (id) VALUES (1)"
        )
        self.assertEqual(
            extract_sql_tables(sql),
            {"dataset", "annotation_feature", "data_asset", "project"},
        )
        captured = {"service_flow": [{"sql": sql}]}
        self.assertEqual(retired_runtime_tables(captured), {("service_flow", "dataset")})
        self.assertNotIn(("service_flow", "annotation"), retired_runtime_tables(captured))

    def test_evidence_policy_accepts_normalized_synthetic_values(self):
        content = (
            "<G6_TEMP_ROOT>/g6_table.tsv\n"
            "g6_research_owner\n"
            "SAMN90000001\n"
        )
        self.assertEqual(evidence_policy_violations(content), ())

    def test_evidence_policy_rejects_protected_secret_and_unknown_accession(self):
        cases = {
            "/home/labuser/rdcheng/gd/manual_files/a.fa": "protected_path",
            "GENEDATA_DB_PASSWORD=not-a-real-test-value": "sensitive_value",
            "SAMN12345678": "unexpected_accession:SAMN12345678",
            "person@example.org": "email_address",
        }
        for content, expected in cases.items():
            with self.subTest(content=content):
                self.assertIn(expected, evidence_policy_violations(content))

    def test_recorder_normalizes_temp_root_and_rejects_bad_tsv_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "root"
            evidence = Path(directory) / "evidence"
            root.mkdir()
            recorder = G6EvidenceRecorder(evidence, temp_root=root)
            recorder.write_text("path.txt", f"{root / 'g6_table.tsv'}\n")
            self.assertEqual(
                (evidence / "path.txt").read_text(encoding="utf-8"),
                "<G6_TEMP_ROOT>\\g6_table.tsv\n",
            )
            with self.assertRaisesRegex(ValueError, "row width"):
                recorder.write_tsv("invalid.tsv", ("a", "b"), [("one",)])

    def test_g6_workflow_is_default_off_isolated_and_mutually_exclusive(self):
        repository = Path(__file__).resolve().parents[4]
        workflow = (repository / ".github" / "workflows" / "ci.yml").read_text(
            encoding="utf-8"
        )
        for required in (
            "run_g6:",
            "default: false",
            "inputs.run_g6 && !inputs.run_g5",
            "inputs.run_g5 && !inputs.run_g6",
            "gene_manage_g6_flow",
            "mysql:8.0.45",
            "GENEDATA_G6_EVIDENCE_DIR",
            "expected_commit",
        ):
            self.assertIn(required, workflow)
        self.assertIn('"true-true":"invalid"', workflow)


class Phase3GateEG6FlowTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        expected_root = os.environ.get("GENEDATA_G6_TEMP_ROOT")
        if expected_root:
            self.assertEqual(self.root.parent, Path(expected_root).resolve())
        self.roots = {
            "g6": {"path": str(self.root), "internal_uri": "/_g6/"},
        }
        self.registry = load_data_asset_registry()
        self.captured = {}
        self.import_rows = []
        self.permission_rows = []
        self._create_users()
        self.reference_batch = self._build_reference_batch()
        self.research_batch = self._build_research_batch()

    def test_fixed_end_to_end_flow(self):
        self._assert_isolated_database()
        self._assert_registry_contract()
        baseline = self._business_counts()

        for label, batch, actor in self._base_batches():
            before = self._manifest_counts()
            plan = self._run_batch(batch, actor, "dry_run", surface="batch_import")
            after = self._manifest_counts()
            self.assertEqual(self._business_counts(), baseline)
            self._record_import_phase(f"{label}_dry_run", before, after, plan)

            before = self._manifest_counts()
            plan = self._run_batch(batch, actor, "apply", surface="batch_import")
            first = self._business_counts()
            after = self._manifest_counts()
            self._record_import_phase(f"{label}_first_apply", before, after, plan)

            before = self._manifest_counts()
            plan = self._run_batch(batch, actor, "apply", surface="batch_import")
            after = self._manifest_counts()
            self.assertEqual(self._business_counts(), first)
            self._record_import_phase(f"{label}_repeat_apply", before, after, plan)
            baseline = first

        self._assert_base_checkpoint()
        self._assert_conflict_batch_rolls_back()

        with CaptureQueriesContext(connection) as queries:
            integrity_rows = self._verify_files()
            self._exercise_memberships()
            self._activate_contexts()
            assets = self._exercise_asset_lifecycle()
        self._capture("service_flow", queries)

        with CaptureQueriesContext(connection) as queries:
            query_page = query_data_assets(user=self.users["g6_outsider"])
        self._capture("internal_query", queries)
        self.assertEqual(
            {item["asset_code"] for item in query_page.items},
            {"G6-REFERENCE-001", "G6-TABLE-001"},
        )

        with CaptureQueriesContext(connection) as queries:
            resolved_asset, resolved_file, _index = resolve_jbrowse_reference_asset(
                assets["reference"],
                user=self.users["g6_outsider"],
                roots=self.roots,
            )
        self._capture("jbrowse_index", queries)
        self.assertEqual(resolved_asset.asset_code, "G6-REFERENCE-001")
        self.assertEqual(resolved_file.file_name, "g6_reference.fa")

        table_file = DataFile.objects.get(file_name="g6_table.tsv")
        with CaptureQueriesContext(connection) as queries:
            decision = resolve_data_asset_file_content_access(
                assets["table"],
                table_file,
                user=self.users["g6_outsider"],
                roots=self.roots,
            )
        self._capture("file_delivery", queries)
        self.assertTrue(decision.allowed)

        self._assert_permission_matrix(assets)
        self._assert_final_counts()
        self.assertFalse(retired_runtime_tables(self.captured))
        self._write_evidence(integrity_rows)

    def _create_users(self):
        manager = get_user_model().objects
        names = (
            "g6_ref_owner",
            "g6_research_owner",
            "g6_second_owner",
            "g6_manager",
            "g6_contributor",
            "g6_viewer",
            "g6_outsider",
            "g6_inactive",
        )
        self.users = {}
        for name in names:
            user = manager.create_user(username=name)
            user.set_unusable_password()
            user.save(update_fields=["password"])
            self.users[name] = user

    def _build_reference_batch(self):
        return self._build_batch(
            "G6-REFERENCE-BATCH-001",
            files={"g6_reference.fa": FILE_FIXTURES["g6_reference.fa"]},
            manifests={
                "projects": [
                    ["G6-REF", "G6 reference project", "synthetic G6 project"],
                ],
                "files": [
                    ["REF_FILE", "g6_reference.fa", FILE_FIXTURES["g6_reference.fa"][1], "", "synthetic"],
                ],
                "assets": [[
                    "G6-REFERENCE-001", "G6-REF", "sequence", "reference_genome",
                    "G6 reference", "1", "public", "synthetic",
                    json.dumps({"assembly_method": "synthetic", "coverage": 1}),
                ]],
                "asset_files": [["G6-REFERENCE-001", "REF_FILE", "genome_fasta", "0", "true"]],
                "external_identifiers": [[
                    "data_asset", "G6-REFERENCE-001", "assembly_accession", "GCA_900000001.1",
                ]],
            },
        )

    def _build_research_batch(self):
        research_files = {
            name: FILE_FIXTURES[name]
            for name in ("g6_reads.fastq", "g6_table.tsv", "g6_corrupt.tsv")
        }
        return self._build_batch(
            "G6-RESEARCH-BATCH-001",
            files=research_files,
            manifests={
                "projects": [["G6-RESEARCH", "G6 research project", "synthetic G6 project"]],
                "contexts": [
                    ["G6-MATERIAL-001", "G6-RESEARCH", "material", "basic_material", "G6 material", "", json.dumps({"material_type": "cultivar", "taxon": {"scientific_name": "Oryza sativa"}})],
                    ["G6-SAMPLE-001", "G6-RESEARCH", "sample", "basic_sample", "G6 sample", "", json.dumps({"scientific_name": "Oryza sativa", "tissue": "leaf"})],
                    ["G6-EXPERIMENT-001", "G6-RESEARCH", "experiment", "basic_experiment", "G6 experiment", "", json.dumps({"instrument": "G6 sequencer", "protocol": "synthetic"})],
                ],
                "context_relations": [["G6-SAMPLE-001", "collected_from", "G6-MATERIAL-001"]],
                "files": [
                    ["READ_FILE", "g6_reads.fastq", FILE_FIXTURES["g6_reads.fastq"][1], "", "synthetic"],
                    ["TABLE_FILE", "g6_table.tsv", FILE_FIXTURES["g6_table.tsv"][1], "", "synthetic"],
                    ["CORRUPT_FILE", "g6_corrupt.tsv", FILE_FIXTURES["g6_corrupt.tsv"][1], "", "synthetic negative"],
                ],
                "assets": [
                    ["G6-READS-001", "G6-RESEARCH", "sequence", "raw_read_collection", "G6 reads", "1", "lab_internal", "synthetic", json.dumps({"library_layout": "single", "library_strategy": "WGS", "platform": "G6"})],
                    ["G6-TABLE-001", "G6-RESEARCH", "table", "research_table", "G6 table", "1", "public", "synthetic", json.dumps({"delimiter": "tab"})],
                ],
                "asset_files": [
                    ["G6-READS-001", "READ_FILE", "read_fastq", "0", "true"],
                    ["G6-TABLE-001", "TABLE_FILE", "primary_table", "0", "true"],
                ],
                "asset_contexts": [
                    ["G6-READS-001", "G6-SAMPLE-001", "source_sample", "0"],
                    ["G6-READS-001", "G6-EXPERIMENT-001", "produced_by_experiment", "0"],
                ],
                "external_identifiers": [
                    ["project", "G6-RESEARCH", "bioproject", "PRJNA9000001"],
                    ["project", "G6-RESEARCH", "sra_study", "SRP9000001"],
                    ["context", "G6-SAMPLE-001", "biosample", "SAMN90000001"],
                    ["context", "G6-SAMPLE-001", "sra_sample", "SRS9000001"],
                    ["context", "G6-EXPERIMENT-001", "sra_experiment", "SRX9000001"],
                    ["data_asset", "G6-READS-001", "sra_run", "SRR9000001"],
                ],
            },
        )

    def _build_batch(self, batch_id, *, files, manifests):
        batch = self.root / batch_id
        (batch / "files").mkdir(parents=True)
        (batch / "metadata").mkdir()
        (batch / "batch.yaml").write_text(
            f"batch_id: {batch_id}\nsource: g6-synthetic\nsource_version: 1\ndescription: synthetic G6 flow\n",
            encoding="utf-8",
            newline="\n",
        )
        for name, (content, expected_sha) in files.items():
            self.assertEqual(len(content), {"g6_table.tsv": 19, "g6_corrupt.tsv": 19}.get(name, 16))
            self.assertEqual(hashlib.sha256(content).hexdigest(), expected_sha)
            (batch / "files" / name).write_bytes(content)
        for name, rows in manifests.items():
            headers = {
                "projects": ["project_code", "project_name", "description"],
                "contexts": ["context_code", "project_code", "context_type_key", "profile_key", "name", "description", "metadata_json"],
                "context_relations": ["source_context_code", "relation_type", "target_context_code"],
                "files": ["file_key", "relative_path", "sha256", "md5", "description"],
                "assets": ["asset_code", "project_code", "data_type_key", "profile_key", "name", "version", "visibility", "description", "metadata_json"],
                "asset_files": ["asset_code", "file_key", "file_role", "position", "is_primary"],
                "asset_contexts": ["asset_code", "context_code", "relation_type", "position"],
                "asset_relations": ["source_asset_code", "relation_type", "target_asset_code"],
                "external_identifiers": ["target_kind", "target_code", "namespace_key", "display_value"],
            }[name]
            with (batch / "metadata" / f"{name}.tsv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
                writer.writerow(headers)
                writer.writerows(rows)
        return batch

    def _base_batches(self):
        return (
            ("reference", self.reference_batch, self.users["g6_ref_owner"]),
            ("research", self.research_batch, self.users["g6_research_owner"]),
        )

    @staticmethod
    def _read_batch_plan(batch):
        with (batch / "reports" / "batch_plan.tsv").open(
            "r", encoding="utf-8", newline=""
        ) as handle:
            return {
                row["manifest"]: {
                    "created": int(row["created"]),
                    "reused": int(row["reused"]),
                }
                for row in csv.DictReader(handle, delimiter="\t")
            }

    def _record_import_phase(self, phase, before, after, plan):
        for object_type in sorted(plan):
            self.import_rows.append(
                (
                    phase,
                    object_type,
                    before[object_type],
                    after[object_type],
                    plan[object_type]["created"],
                    plan[object_type]["reused"],
                    "passed",
                )
            )

    @staticmethod
    def _manifest_counts():
        return {
            "projects": Project.objects.count(),
            "contexts": ContextEntity.objects.count(),
            "context_relations": ContextRelation.objects.count(),
            "files": DataFile.objects.count(),
            "assets": DataAsset.objects.count(),
            "asset_files": AssetFileMembership.objects.count(),
            "asset_contexts": AssetContextLink.objects.count(),
            "asset_relations": DataAssetRelation.objects.count(),
            "external_identifiers": ExternalIdentifier.objects.count(),
        }

    def _run_batch(self, batch, actor, mode, *, surface=None):
        output = io.StringIO()
        kwargs = {
            "batch_dir": batch,
            "username": actor.username,
            "stdout": output,
            mode: True,
        }
        if surface:
            with CaptureQueriesContext(connection) as queries:
                call_command("import_data_batch", **kwargs)
            self._capture(surface, queries)
        else:
            call_command("import_data_batch", **kwargs)
        self.assertIn("READY_TO_IMPORT=YES", output.getvalue())
        return self._read_batch_plan(batch)

    def _assert_conflict_batch_rolls_back(self):
        conflict = self._build_batch(
            "G6-CONFLICT-BATCH-001",
            files={},
            manifests={
                "projects": [["G6-ROLLBACK", "rollback", "synthetic rollback"]],
                "contexts": [["G6-ROLLBACK-SAMPLE", "G6-ROLLBACK", "sample", "basic_sample", "rollback", "", "{}"]],
                "external_identifiers": [["context", "G6-ROLLBACK-SAMPLE", "biosample", "SAMN90000001"]],
            },
        )
        before = self._business_counts()
        with CaptureQueriesContext(connection) as queries, self.assertRaises(CommandError):
            call_command(
                "import_data_batch",
                batch_dir=conflict,
                username=self.users["g6_research_owner"].username,
                apply=True,
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            )
        self._capture("batch_import", queries)
        after = self._business_counts()
        self.assertEqual(after, before)
        self.assertFalse(Project.objects.filter(project_code="G6-ROLLBACK").exists())
        self.import_rows.append(
            (
                "conflict_rollback",
                "all_business_objects",
                sum(before.values()),
                sum(after.values()),
                0,
                0,
                "passed",
            )
        )

    def _verify_files(self):
        rows = []
        corrupt_path = self.research_batch / "files" / "g6_corrupt.tsv"
        corrupt_path.write_bytes(b"sample\tvalue\nS01\t2\n")
        for data_file in DataFile.objects.order_by("file_name"):
            result = verify_and_mark_datafile_available(data_file=data_file, roots=self.roots)
            expected = "quarantined" if data_file.file_name == "g6_corrupt.tsv" else "available"
            self.assertEqual(result.status, expected)
            rows.append((data_file.file_name, data_file.file_size, data_file.sha256, result.status, result.reason))
        return rows

    def _exercise_memberships(self):
        project = Project.objects.get(project_code="G6-RESEARCH")
        owner = self.users["g6_research_owner"]
        add_project_member(project=project, actor=owner, user=self.users["g6_second_owner"], role="owner", reason="G6 second owner")
        add_project_member(project=project, actor=owner, user=self.users["g6_manager"], role="manager", reason="G6 manager")
        add_project_member(project=project, actor=owner, user=self.users["g6_contributor"], role="contributor")
        add_project_member(project=project, actor=owner, user=self.users["g6_viewer"], role="viewer")
        change_project_member_role(project=project, actor=owner, user=self.users["g6_viewer"], role="contributor")
        change_project_member_role(project=project, actor=owner, user=self.users["g6_viewer"], role="viewer")
        add_project_member(project=project, actor=owner, user=self.users["g6_inactive"], role="viewer")
        remove_project_member(project=project, actor=owner, user=self.users["g6_inactive"])
        add_project_member(project=project, actor=owner, user=self.users["g6_inactive"], role="viewer")
        inactive = self.users["g6_inactive"]
        inactive.is_active = False
        inactive.save(update_fields=["is_active"])

    def _activate_contexts(self):
        manager = self.users["g6_manager"]
        for code in ("G6-MATERIAL-001", "G6-EXPERIMENT-001", "G6-SAMPLE-001"):
            transition_context(
                context=ContextEntity.objects.get(context_code=code),
                actor=manager,
                action="activate",
            )

    def _exercise_asset_lifecycle(self):
        owner = self.users["g6_research_owner"]
        manager = self.users["g6_manager"]
        contributor = self.users["g6_contributor"]
        reference = DataAsset.objects.get(asset_code="G6-REFERENCE-001")
        ref_owner = self.users["g6_ref_owner"]
        for action in ("submit", "approve", "release"):
            transition_data_asset(asset=reference, actor=ref_owner, action=action)
            reference.refresh_from_db()

        table = DataAsset.objects.get(asset_code="G6-TABLE-001")
        add_asset_relation(
            asset=table,
            target_asset=reference,
            relation_type="uses_reference",
            actor=owner,
        )
        table.refresh_from_db()
        reads = DataAsset.objects.get(asset_code="G6-READS-001")
        for asset in (reads, table):
            transition_data_asset(asset=asset, actor=owner, action="submit")
            asset.refresh_from_db()
            transition_data_asset(asset=asset, actor=manager, action="approve")
            asset.refresh_from_db()
            transition_data_asset(asset=asset, actor=owner, action="release")
            asset.refresh_from_db()

        table_file = DataFile.objects.get(file_name="g6_table.tsv")
        common = {
            "project": Project.objects.get(project_code="G6-RESEARCH"),
            "data_type_key": "table",
            "profile_key": "research_table",
            "created_by": contributor,
            "metadata": {"delimiter": "tab"},
            "file_memberships": [AssetFileInput(table_file, "primary_table", is_primary=True)],
        }
        returned = create_data_asset(asset_code="G6-RETURN-001", visibility="private", **common)
        transition_data_asset(asset=returned, actor=contributor, action="submit")
        returned.refresh_from_db()
        transition_data_asset(asset=returned, actor=manager, action="return", reason="G6 return path")
        returned.refresh_from_db()
        transition_data_asset(asset=returned, actor=contributor, action="submit")
        returned.refresh_from_db()
        transition_data_asset(asset=returned, actor=manager, action="approve")
        returned.refresh_from_db()
        transition_data_asset(asset=returned, actor=owner, action="release")
        returned.refresh_from_db()
        transition_data_asset(asset=returned, actor=owner, action="archive", reason="G6 archive path")
        returned.refresh_from_db()

        withdrawn = create_data_asset(asset_code="G6-WITHDRAW-001", visibility="lab_internal", **common)
        transition_data_asset(asset=withdrawn, actor=contributor, action="submit")
        withdrawn.refresh_from_db()
        transition_data_asset(asset=withdrawn, actor=manager, action="approve")
        withdrawn.refresh_from_db()
        transition_data_asset(asset=withdrawn, actor=manager, action="withdraw_approval", reason="G6 withdraw path")
        withdrawn.refresh_from_db()
        return {
            "reference": reference,
            "reads": reads,
            "table": table,
            "returned": returned,
            "withdrawn": withdrawn,
        }

    def _assert_permission_matrix(self, assets):
        cases = (
            ("public_outsider", "outsider", assets["table"], self.users["g6_outsider"], True),
            ("internal_viewer", "viewer", assets["reads"], self.users["g6_viewer"], True),
            ("internal_outsider", "outsider", assets["reads"], self.users["g6_outsider"], False),
            ("internal_inactive", "inactive_viewer", assets["reads"], self.users["g6_inactive"], False),
            ("private_creator", "contributor_creator", assets["returned"], self.users["g6_contributor"], True),
            ("private_viewer", "viewer", assets["returned"], self.users["g6_viewer"], False),
            ("internal_draft_viewer", "viewer", assets["withdrawn"], self.users["g6_viewer"], True),
        )
        for label, actor_role, asset, user, expected in cases:
            decision = resolve_data_asset_access(asset, user=user)
            self.assertEqual(decision.allowed, expected, label)
            self.permission_rows.append(
                (
                    label,
                    actor_role,
                    asset.asset_code,
                    "view",
                    expected,
                    decision.allowed,
                    decision.reason,
                )
            )

    def _assert_registry_contract(self):
        rows = []
        file_hashes = {}
        for name, expected in REGISTRY_HASHES.items():
            path = DEFAULT_REGISTRY_DIRECTORY / name
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(actual, expected)
            file_hashes[name] = actual
        expected_assets = {
            ("sequence", "reference_genome"): "4.0.0",
            ("sequence", "raw_read_collection"): "1.0.0",
            ("table", "research_table"): "3.0.0",
        }
        for key, version in expected_assets.items():
            profile = self.registry.resolve_current_asset_profile(*key)
            self.assertEqual(profile.schema_version, version)
            rows.append((
                "asset_profiles.json",
                file_hashes["asset_profiles.json"],
                self.registry.registry_version,
                f"{key[0]}/{key[1]}",
                version,
                profile.schema_digest,
            ))
        expected_contexts = {
            ("material", "basic_material"): "1.0.0",
            ("sample", "basic_sample"): "2.0.0",
            ("experiment", "basic_experiment"): "1.0.0",
        }
        for key, version in expected_contexts.items():
            profile = self.registry.resolve_current_context_profile(*key)
            self.assertEqual(profile.schema_version, version)
            rows.append((
                "context_profiles.json",
                file_hashes["context_profiles.json"],
                self.registry.registry_version,
                f"{key[0]}/{key[1]}",
                version,
                profile.schema_digest,
            ))
        for key in ("uses_reference", "source_sample", "produced_by_experiment", "collected_from"):
            rule = self.registry.resolve_current_relation(key)
            self.assertEqual(rule.version, "1.0.0")
            rows.append((
                "relation_registry.json",
                file_hashes["relation_registry.json"],
                self.registry.registry_version,
                key,
                rule.version,
                rule.digest,
            ))
        namespace_versions = {
            "bioproject": "1.0.0", "biosample": "1.0.0", "assembly_accession": "2.0.0",
            "sra_run": "2.0.0", "sra_study": "1.0.0", "sra_sample": "1.0.0",
            "sra_experiment": "1.0.0",
        }
        for key, version in namespace_versions.items():
            rule = self.registry.resolve_current_namespace(key)
            self.assertEqual(rule.version, version)
            rows.append((
                "namespace_registry.json",
                file_hashes["namespace_registry.json"],
                self.registry.registry_version,
                key,
                rule.version,
                rule.digest,
            ))
        self.registry_rows = rows

    def _assert_isolated_database(self):
        if not os.environ.get("GENEDATA_G6_EVIDENCE_DIR"):
            return
        self.assertEqual(os.environ.get("GENEDATA_DB_HOST"), "127.0.0.1")
        self.assertEqual(os.environ.get("GENEDATA_DB_NAME"), "gene_manage_g6_flow")
        self.assertEqual(connection.settings_dict["NAME"], "test_gene_manage_g6_flow")

    def _assert_base_checkpoint(self):
        expected = {
            "users": 8,
            "projects": 2,
            "memberships": 2,
            "contexts": 3,
            "data_files": 4,
            "assets": 3,
            "asset_files": 3,
            "asset_contexts": 2,
            "context_relations": 1,
            "asset_relations": 0,
            "external_identifiers": 7,
        }
        self.assertEqual(self._business_counts(include_audit=False), expected)

    def _assert_final_counts(self):
        self.assertEqual(ProjectMembership.objects.count(), 7)
        self.assertEqual(DataAsset.objects.count(), 5)
        self.assertEqual(AssetFileMembership.objects.count(), 5)
        self.assertEqual(DataAssetRelation.objects.count(), 1)

    def _business_counts(self, *, include_audit=True):
        counts = {
            "users": get_user_model().objects.count(),
            "projects": Project.objects.count(),
            "memberships": ProjectMembership.objects.count(),
            "contexts": ContextEntity.objects.count(),
            "data_files": DataFile.objects.count(),
            "assets": DataAsset.objects.count(),
            "asset_files": AssetFileMembership.objects.count(),
            "asset_contexts": AssetContextLink.objects.count(),
            "context_relations": ContextRelation.objects.count(),
            "asset_relations": DataAssetRelation.objects.count(),
            "external_identifiers": ExternalIdentifier.objects.count(),
        }
        if include_audit:
            counts["audit_events"] = CoreAuditEvent.objects.count()
        return counts

    def _capture(self, surface, queries):
        self.captured.setdefault(surface, []).extend(queries.captured_queries)

    def _write_evidence(self, integrity_rows):
        recorder = G6EvidenceRecorder(temp_root=self.root)
        if not recorder.enabled:
            return
        recorder.write_tsv(
            "registry_snapshot.txt",
            ("file", "sha256", "registry_version", "current_key", "current_version", "entry_digest"),
            sorted(self.registry_rows),
        )
        expected_counts = {
            "users": 8,
            "projects": 2,
            "memberships": 7,
            "contexts": 3,
            "data_files": 4,
            "assets": 5,
            "asset_files": 5,
            "asset_contexts": 2,
            "context_relations": 1,
            "asset_relations": 1,
            "external_identifiers": 7,
            "audit_events": 47,
        }
        actual_counts = self._business_counts()
        self.assertEqual(actual_counts, expected_counts)
        recorder.write_tsv(
            "object_counts.tsv",
            ("object_type", "expected_count", "actual_count", "result"),
            (
                (name, expected_counts[name], actual_counts[name], "passed")
                for name in sorted(expected_counts)
            ),
        )
        audit_rows = CoreAuditEvent.objects.select_related("project", "asset", "context", "subject_user").order_by("id")
        recorder.write_tsv(
            "lifecycle_events.tsv",
            ("sequence", "target_code", "operation", "before_status", "after_status", "audit_event_type", "result"),
            (
                (
                    sequence,
                    event.asset.asset_code if event.asset_id else event.context.context_code if event.context_id else event.subject_user.username,
                    event.event_type,
                    event.from_value,
                    event.to_value,
                    event.event_type,
                    "passed",
                )
                for sequence, event in enumerate(audit_rows, 1)
            ),
        )
        recorder.write_tsv(
            "permission_matrix.tsv",
            ("scenario", "actor_role", "target_code", "operation", "expected", "actual", "reason_code"),
            self.permission_rows,
        )
        recorder.write_tsv(
            "import_idempotency.tsv",
            ("phase", "object_type", "before_count", "after_count", "created", "reused", "result"),
            self.import_rows,
        )
        recorder.write_tsv("runtime_tables.tsv", ("call_surface", "table_name"), runtime_table_rows(self.captured))
        recorder.write_text(
            "legacy_table_assertions.txt",
            "".join(f"{table}\tABSENT_RUNTIME_ACCESS\n" for table in sorted(RETIRED_TABLES))
            + "extractor_positive_test\tPASS\n"
            + "extractor_negative_test\tPASS\n",
        )
        recorder.write_tsv(
            "file_integrity.tsv",
            ("file_name", "bytes", "sha256", "status", "reason"),
            integrity_rows,
        )
        recorder.assert_safe(
            required_names={
                "registry_snapshot.txt",
                "object_counts.tsv",
                "lifecycle_events.tsv",
                "permission_matrix.tsv",
                "import_idempotency.tsv",
                "runtime_tables.tsv",
                "legacy_table_assertions.txt",
                "file_integrity.tsv",
            }
        )
