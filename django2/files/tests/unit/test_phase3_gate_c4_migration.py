import importlib
from types import SimpleNamespace
from unittest.mock import Mock

from django.db.migrations import DeleteModel, RunPython
from django.test import SimpleTestCase


class Phase3GateC4MigrationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.migration = importlib.import_module(
            "files.migrations.0036_phase3_c4_remove_legacy_data_access_token"
        )

    @staticmethod
    def migration_objects(row_count):
        manager = Mock()
        manager.using.return_value = manager
        manager.count.return_value = row_count
        token_model = SimpleNamespace(
            _default_manager=manager,
            _meta=SimpleNamespace(db_table="data_access_token"),
        )
        apps = Mock()
        apps.get_model.return_value = token_model
        schema_editor = SimpleNamespace(
            connection=SimpleNamespace(alias="migration_database")
        )
        return apps, token_model, schema_editor

    def test_guard_allows_an_empty_legacy_token_table(self):
        apps, token_model, schema_editor = self.migration_objects(0)

        self.migration.require_c4_legacy_token_table_empty(apps, schema_editor)

        apps.get_model.assert_called_once_with("files", "DataAccessToken")
        token_model._default_manager.using.assert_called_once_with(
            "migration_database"
        )
        token_model._default_manager.count.assert_called_once_with()

    def test_guard_reports_a_nonempty_legacy_token_table(self):
        apps, _token_model, schema_editor = self.migration_objects(3)

        with self.assertRaises(RuntimeError) as raised:
            self.migration.require_c4_legacy_token_table_empty(apps, schema_editor)

        self.assertIn("data_access_token=3", str(raised.exception))

    def test_guard_runs_before_the_model_is_deleted(self):
        operations = self.migration.Migration.operations

        self.assertEqual(
            self.migration.Migration.dependencies,
            [("files", "0035_phase3_c3_remove_legacy_domain_entities")],
        )
        self.assertEqual(len(operations), 2)
        self.assertIsInstance(operations[0], RunPython)
        self.assertIsInstance(operations[1], DeleteModel)
        self.assertEqual(operations[1].name, "DataAccessToken")
