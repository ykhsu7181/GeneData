from django.apps import apps
from django.db import connection
from django.test import TestCase


REQUIRED_TABLES = {
    "annotation_feature",
    "annotation_feature_index",
    "asset_context_link",
    "asset_file_membership",
    "context_entity",
    "context_relation",
    "core_audit_event",
    "data_asset",
    "data_asset_relation",
    "data_file",
    "external_identifier",
    "project",
    "project_membership",
    "species",
}

RETIRED_TABLES = {
    "accession",
    "accession_external_mapping",
    "annotation",
    "assembly",
    "data_access_token",
    "data_asset_accession",
    "data_asset_annotation",
    "data_asset_assembly",
    "data_asset_sample",
    "dataset",
    "dataset_accession",
    "file_relation",
    "files_genomefile",
    "sample",
}

RETIRED_COLUMNS = {
    "annotation_feature_index": {"annotation_id"},
    "data_file": {
        "access_level",
        "dataset_id",
        "publication_status",
        "published_at",
        "published_by_id",
    },
    "project": {"owner_id"},
}

REQUIRED_CONSTRAINTS_AND_INDEXES = {
    "annotation_feature": {"idx_af_seq_interval"},
    "asset_file_membership": {
        "idx_afm_asset_role_pos",
        "uniq_asset_data_file",
    },
    "data_asset": {"idx_da_project_status"},
    "data_asset_relation": {"uniq_data_asset_relation"},
    "external_identifier": {"uniq_external_identifier"},
    "project_membership": {"uniq_project_membership_user"},
}

RETIRED_MODELS = (
    "Accession",
    "AccessionExternalMapping",
    "Annotation",
    "Assembly",
    "DataAccessToken",
    "DataAssetAccession",
    "DataAssetAnnotation",
    "DataAssetAssembly",
    "DataAssetSample",
    "Dataset",
    "DatasetAccession",
    "FileRelation",
    "GenomeFile",
    "Sample",
)


class Phase3GateDFinalSchemaTests(TestCase):
    def test_required_tables_exist_and_retired_tables_are_absent(self):
        table_names = set(connection.introspection.table_names())

        self.assertTrue(REQUIRED_TABLES <= table_names)
        self.assertFalse(RETIRED_TABLES & table_names)

    def test_retired_models_are_absent_from_runtime_registry(self):
        for model_name in RETIRED_MODELS:
            with self.subTest(model_name=model_name):
                with self.assertRaises(LookupError):
                    apps.get_model("files", model_name)

    def test_retired_columns_are_absent(self):
        with connection.cursor() as cursor:
            for table_name, retired_columns in RETIRED_COLUMNS.items():
                with self.subTest(table_name=table_name):
                    description = connection.introspection.get_table_description(
                        cursor,
                        table_name,
                    )
                    columns = {column.name for column in description}
                    self.assertFalse(retired_columns & columns)

    def test_annotation_index_uses_required_data_asset_relation(self):
        annotation_index_model = apps.get_model(
            "files",
            "AnnotationFeatureIndex",
        )
        annotation_asset = annotation_index_model._meta.get_field("annotation_asset")

        self.assertFalse(annotation_asset.null)
        self.assertEqual(annotation_asset.remote_field.model._meta.db_table, "data_asset")

        with connection.cursor() as cursor:
            description = connection.introspection.get_table_description(
                cursor,
                annotation_index_model._meta.db_table,
            )
            columns = {column.name: column for column in description}
            constraints = connection.introspection.get_constraints(
                cursor,
                annotation_index_model._meta.db_table,
            )

        self.assertIn("annotation_asset_id", columns)
        self.assertFalse(columns["annotation_asset_id"].null_ok)
        self.assertTrue(
            any(
                constraint.get("foreign_key") == ("data_asset", "id")
                for constraint in constraints.values()
            )
        )

    def test_key_constraints_and_indexes_exist_in_database(self):
        with connection.cursor() as cursor:
            for table_name, required_names in REQUIRED_CONSTRAINTS_AND_INDEXES.items():
                with self.subTest(table_name=table_name):
                    constraints = connection.introspection.get_constraints(
                        cursor,
                        table_name,
                    )
                    self.assertTrue(required_names <= set(constraints))
