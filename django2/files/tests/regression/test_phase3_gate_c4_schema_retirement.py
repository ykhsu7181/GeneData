from django.apps import apps
from django.db import connection
from django.test import TestCase


class Phase3GateC4SchemaRetirementTests(TestCase):
    def test_legacy_token_model_is_absent_from_the_runtime_registry(self):
        with self.assertRaises(LookupError):
            apps.get_model("files", "DataAccessToken")

    def test_legacy_token_table_is_absent_and_authorization_tables_remain(self):
        table_names = set(connection.introspection.table_names())

        self.assertNotIn("data_access_token", table_names)
        self.assertIn("project_membership", table_names)
        self.assertIn("data_asset", table_names)
