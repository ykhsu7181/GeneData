from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from files.models import DataAsset, DataFile
from files.services.context_service import create_context
from files.services.data_asset_query_service import (
    DataAssetQueryError, query_data_assets,
)
from files.services.data_asset_service import (
    AssetContextInput, AssetFileInput, AssetRelationInput, create_data_asset,
)
from files.services.external_identifier_service import add_external_identifier
from files.services.project_service import add_project_member, create_project


class DataAssetQueryServiceTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="query-owner")
        self.viewer = users.create_user(username="query-viewer")
        self.outsider = users.create_user(username="query-outsider")
        self.project = create_project(creator=self.owner, project_code="QUERY_PROJECT")
        add_project_member(
            project=self.project, actor=self.owner, user=self.viewer, role="viewer"
        )
        self.sample = create_context(
            context_code="QUERY_SAMPLE", project=self.project,
            context_type_key="sample", profile_key="basic_sample",
            actor=self.owner, metadata={"tissue": "leaf"},
        )
        self.file = DataFile.objects.create(
            file_code="QUERY_FILE", file_name="reads.fastq.gz",
            file_path="/query/reads.fastq.gz", file_size=10, sha256="a" * 64,
        )
        self.reads = create_data_asset(
            asset_code="QUERY_READS", project=self.project,
            data_type_key="sequence", profile_key="raw_read_collection",
            created_by=self.owner,
            metadata={
                "library_layout": "paired", "platform": "Illumina",
                "library_strategy": "RNA-Seq",
            },
            file_memberships=[AssetFileInput(self.file, "read_fastq", is_primary=True)],
            context_links=[AssetContextInput(self.sample, "source_sample")],
        )
        add_external_identifier(
            namespace_key="sra_run", display_value="SRR123456",
            asset=self.reads, actor=self.owner,
        )

    def test_authorization_precedes_pagination(self):
        self.assertEqual(query_data_assets(user=self.owner, limit=1).total, 1)
        self.assertEqual(query_data_assets(user=self.outsider, limit=1).total, 0)
        self.assertEqual(query_data_assets(user=self.viewer, limit=1).total, 0)

        DataAsset.objects.filter(pk=self.reads.pk).update(visibility="lab_internal")
        self.assertEqual(query_data_assets(user=self.viewer, limit=1).total, 1)
        self.assertEqual(query_data_assets(user=self.outsider, limit=1).total, 0)

        DataAsset.objects.filter(pk=self.reads.pk).update(
            visibility="public", status="released"
        )
        page = query_data_assets(user=None, limit=1, offset=0)
        self.assertEqual(page.total, 1)
        self.assertEqual(len(page.items), 1)
        self.assertEqual(
            page.items[0]["metadata"],
            {"library_layout": "paired", "platform": "Illumina"},
        )

    def test_context_and_external_identifier_filters(self):
        by_context = query_data_assets(
            user=self.owner, context_code=self.sample.context_code
        )
        by_identifier = query_data_assets(
            user=self.owner, namespace_key="sra_run", external_value="srr123456"
        )
        self.assertEqual(by_context.items[0]["asset_code"], self.reads.asset_code)
        self.assertEqual(by_identifier.items[0]["asset_code"], self.reads.asset_code)
        with self.assertRaises(DataAssetQueryError):
            query_data_assets(user=self.owner, namespace_key="sra_run")

    def test_projection_reauthorizes_files_contexts_and_relations_without_path(self):
        target_file = DataFile.objects.create(
            file_code="QUERY_REF_OLD_FILE", file_name="old.fa",
            file_path="/query/old.fa", file_size=4, sha256="b" * 64,
        )
        source_file = DataFile.objects.create(
            file_code="QUERY_REF_NEW_FILE", file_name="new.fa",
            file_path="/query/new.fa", file_size=4, sha256="c" * 64,
        )
        old = create_data_asset(
            asset_code="QUERY_REF_OLD", project=self.project,
            data_type_key="sequence", profile_key="reference_genome",
            created_by=self.owner,
            file_memberships=[AssetFileInput(target_file, "genome_fasta", is_primary=True)],
        )
        create_data_asset(
            asset_code="QUERY_REF_NEW", project=self.project,
            data_type_key="sequence", profile_key="reference_genome",
            created_by=self.owner,
            file_memberships=[AssetFileInput(source_file, "genome_fasta", is_primary=True)],
            asset_relations=[AssetRelationInput(old, "supersedes")],
        )

        page = query_data_assets(user=self.owner, asset_code="QUERY_REF_NEW")
        item = page.items[0]
        self.assertEqual(item["files"][0]["file_code"], "QUERY_REF_NEW_FILE")
        self.assertEqual(item["relations"][0]["asset_code"], "QUERY_REF_OLD")
        self.assertNotIn("file_path", repr(item))

    def test_query_runtime_does_not_touch_legacy_business_tables(self):
        with CaptureQueriesContext(connection) as captured:
            query_data_assets(user=self.owner, project_code=self.project.project_code)
        sql = "\n".join(query["sql"].lower() for query in captured.captured_queries)
        for table in ('"dataset"', '"file_relation"', '"accession"', '"sample"', '"assembly"', '"annotation"'):
            self.assertNotIn(table, sql)
