from django.contrib.auth import get_user_model
from django.test import TestCase

from files.models import DataFile
from files.services.context_service import (
    ContextPermissionDenied,
    create_context,
    create_context_relation,
)
from files.services.data_asset_service import (
    AssetContextInput,
    AssetFileInput,
    DataAssetServiceError,
    create_data_asset,
    update_data_asset_draft,
)
from files.services.external_identifier_service import (
    ExternalIdentifierServiceError,
    add_external_identifier,
)
from files.services.project_service import create_project


class C3RegistryPreconditionTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="c3-owner")
        self.project = create_project(
            creator=self.owner, project_code="C3_REGISTRY_PROJECT"
        )
        self.material = create_context(
            context_code="MATERIAL_IR64",
            project=self.project,
            context_type_key="material",
            profile_key="basic_material",
            actor=self.owner,
            metadata={
                "material_type": "cultivar",
                "taxon": {
                    "scientific_name": "Oryza sativa",
                    "authority": "ncbi_taxonomy",
                    "identifier": "4530",
                },
                "stock_label": "IR64",
            },
        )
        self.sample = create_context(
            context_code="SAMPLE_IR64",
            project=self.project,
            context_type_key="sample",
            profile_key="basic_sample",
            actor=self.owner,
        )
        self.experiment = create_context(
            context_code="EXPERIMENT_IR64",
            project=self.project,
            context_type_key="experiment",
            profile_key="basic_experiment",
            actor=self.owner,
        )
        self.read_file = self._file(
            "C3_READ_FILE", "reads.fastq.gz", "a"
        )
        self.reference_file = self._file(
            "C3_REFERENCE_FILE", "genome.fasta", "b"
        )
        self.reads = create_data_asset(
            asset_code="C3_READS",
            project=self.project,
            data_type_key="sequence",
            profile_key="raw_read_collection",
            created_by=self.owner,
            file_memberships=[AssetFileInput(self.read_file, "read_fastq")],
            context_links=[AssetContextInput(self.sample, "source_sample")],
        )
        self.reference = create_data_asset(
            asset_code="C3_REFERENCE",
            project=self.project,
            data_type_key="sequence",
            profile_key="reference_genome",
            created_by=self.owner,
            file_memberships=[
                AssetFileInput(self.reference_file, "genome_fasta")
            ],
            context_links=[AssetContextInput(self.material, "about_material")],
        )

    @staticmethod
    def _file(code, name, checksum_character):
        return DataFile.objects.create(
            file_code=code,
            file_name=name,
            file_path=f"/not-used/{name}",
            file_size=1,
            sha256=checksum_character * 64,
            availability_status=DataFile.AVAILABILITY_AVAILABLE,
        )

    def test_sample_can_be_collected_from_material_in_same_project_only(self):
        relation = create_context_relation(
            source_context=self.sample,
            target_context=self.material,
            relation_type="collected_from",
            actor=self.owner,
        )
        self.assertEqual(relation.target_context, self.material)

        other_owner = get_user_model().objects.create_user(username="c3-other")
        other_project = create_project(
            creator=other_owner, project_code="C3_OTHER_PROJECT"
        )
        other_material = create_context(
            context_code="OTHER_MATERIAL",
            project=other_project,
            context_type_key="material",
            profile_key="basic_material",
            actor=other_owner,
            metadata={"material_type": "strain"},
        )
        with self.assertRaises(ContextPermissionDenied):
            create_context_relation(
                source_context=self.sample,
                target_context=other_material,
                relation_type="collected_from",
                actor=self.owner,
            )

    def test_reference_genome_accepts_material_context_but_reads_do_not(self):
        self.assertEqual(
            self.reference.context_links.get().context,
            self.material,
        )
        with self.assertRaisesRegex(
            DataAssetServiceError, "Unknown Context link|not allowed"
        ):
            create_data_asset(
                asset_code="C3_READS_BAD_MATERIAL",
                project=self.project,
                data_type_key="sequence",
                profile_key="raw_read_collection",
                created_by=self.owner,
                context_links=[
                    AssetContextInput(self.material, "about_material")
                ],
            )

    def test_sra_and_assembly_namespaces_enforce_target_semantics(self):
        cases = (
            ("sra_study", "SRP123456", {"project": self.project}),
            ("sra_sample", "SRS123456", {"context": self.sample}),
            ("sra_experiment", "SRX123456", {"context": self.experiment}),
            ("sra_run", "SRR123456", {"asset": self.reads}),
            (
                "assembly_accession",
                "GCF_000001405.40",
                {"asset": self.reference},
            ),
        )
        for namespace, value, target in cases:
            with self.subTest(namespace=namespace):
                identifier = add_external_identifier(
                    namespace_key=namespace,
                    display_value=value.lower(),
                    actor=self.owner,
                    **target,
                )
                self.assertEqual(identifier.normalized_value, value)

        invalid = (
            ("sra_experiment", "SRX999999", {"context": self.sample}),
            ("sra_run", "SRR999999", {"asset": self.reference}),
            (
                "assembly_accession",
                "GCA_000001405.1",
                {"asset": self.reads},
            ),
        )
        for namespace, value, target in invalid:
            with self.subTest(namespace=namespace), self.assertRaises(
                ExternalIdentifierServiceError
            ):
                add_external_identifier(
                    namespace_key=namespace,
                    display_value=value,
                    actor=self.owner,
                    **target,
                )

    def test_profile_switch_revalidates_existing_asset_identifiers(self):
        add_external_identifier(
            namespace_key="sra_run",
            display_value="SRR7654321",
            asset=self.reads,
            actor=self.owner,
        )

        with self.assertRaisesRegex(
            DataAssetServiceError, "external identifiers"
        ):
            update_data_asset_draft(
                asset=self.reads,
                actor=self.owner,
                data_type_key="sequence",
                profile_key="reference_genome",
            )

        self.reads.refresh_from_db()
        self.assertEqual(self.reads.profile_key, "raw_read_collection")
