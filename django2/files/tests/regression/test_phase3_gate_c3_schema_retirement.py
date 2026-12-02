from django.apps import apps
from django.db import connection
from django.test import TestCase


RETIRED_MODELS = (
    "Accession",
    "AccessionExternalMapping",
    "Sample",
    "Assembly",
    "Annotation",
)
RETIRED_TABLES = {
    "accession",
    "accession_external_mapping",
    "sample",
    "assembly",
    "annotation",
}
REPLACEMENT_TABLES = {
    "data_asset",
    "context_entity",
    "external_identifier",
    "asset_context_link",
    "data_asset_relation",
}


class Phase3GateC3SchemaRetirementTests(TestCase):
    def test_retired_models_are_absent_from_runtime_registry(self):
        for model_name in RETIRED_MODELS:
            with self.subTest(model_name=model_name):
                with self.assertRaises(LookupError):
                    apps.get_model("files", model_name)

    def test_retired_tables_are_absent_and_replacement_tables_remain(self):
        table_names = set(connection.introspection.table_names())

        self.assertFalse(RETIRED_TABLES & table_names)
        self.assertTrue(REPLACEMENT_TABLES <= table_names)

    def test_species_remains_a_shared_registry_entity(self):
        species_model = apps.get_model("files", "Species")
        table_names = set(connection.introspection.table_names())

        self.assertEqual(species_model._meta.db_table, "species")
        self.assertIn("species", table_names)
