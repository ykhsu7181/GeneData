from django.apps import apps
from django.db import connection
from django.test import TestCase


RETIRED_MODELS = (
    "Dataset",
    "DatasetAccession",
    "FileRelation",
    "DataAssetAccession",
    "DataAssetSample",
    "DataAssetAssembly",
    "DataAssetAnnotation",
)
RETIRED_TABLES = {
    "dataset",
    "dataset_accession",
    "file_relation",
    "data_asset_accession",
    "data_asset_sample",
    "data_asset_assembly",
    "data_asset_annotation",
}
REPLACEMENT_TABLES = {
    "data_asset",
    "asset_file_membership",
    "asset_context_link",
    "data_asset_relation",
    "external_identifier",
}


class Phase3GateC2SchemaRetirementTests(TestCase):
    def test_retired_models_are_absent_from_runtime_registry(self):
        for model_name in RETIRED_MODELS:
            with self.subTest(model_name=model_name):
                with self.assertRaises(LookupError):
                    apps.get_model("files", model_name)

    def test_retired_tables_are_absent_and_replacement_tables_remain(self):
        table_names = set(connection.introspection.table_names())

        self.assertFalse(RETIRED_TABLES & table_names)
        self.assertTrue(REPLACEMENT_TABLES <= table_names)
