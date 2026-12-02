import importlib
from types import SimpleNamespace
from unittest.mock import Mock

from django.db.migrations import DeleteModel, RunPython
from django.test import SimpleTestCase


class Phase3GateC3MigrationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.migration = importlib.import_module(
            "files.migrations.0035_phase3_c3_remove_legacy_domain_entities"
        )

    def apps_with_counts(self, **counts):
        models = {}
        for model_name in self.migration.LEGACY_MODELS:
            manager = Mock()
            manager.using.return_value = manager
            manager.count.return_value = counts.get(model_name, 0)
            models[model_name] = SimpleNamespace(
                _default_manager=manager,
                _meta=SimpleNamespace(db_table=self.table_name(model_name)),
            )

        apps = Mock()
        apps.get_model.side_effect = lambda app_label, model_name: models[model_name]
        schema_editor = SimpleNamespace(
            connection=SimpleNamespace(alias="migration_database")
        )
        return apps, models, schema_editor

    @staticmethod
    def table_name(model_name):
        names = {
            "AccessionExternalMapping": "accession_external_mapping",
            "Sample": "sample",
            "Annotation": "annotation",
            "Assembly": "assembly",
            "Accession": "accession",
        }
        return names[model_name]

    def test_guard_allows_empty_legacy_tables(self):
        apps, models, schema_editor = self.apps_with_counts()

        self.migration.require_c3_legacy_tables_empty(apps, schema_editor)

        self.assertEqual(apps.get_model.call_count, len(self.migration.LEGACY_MODELS))
        for model in models.values():
            model._default_manager.using.assert_called_once_with("migration_database")
            model._default_manager.count.assert_called_once_with()

    def test_guard_reports_every_nonempty_legacy_table(self):
        apps, _models, schema_editor = self.apps_with_counts(
            Accession=2,
            Annotation=5,
        )

        with self.assertRaises(RuntimeError) as raised:
            self.migration.require_c3_legacy_tables_empty(apps, schema_editor)

        message = str(raised.exception)
        self.assertIn("accession=2", message)
        self.assertIn("annotation=5", message)

    def test_delete_order_removes_dependents_before_parents(self):
        operations = self.migration.Migration.operations

        self.assertEqual(len(operations), 6)
        self.assertIsInstance(operations[0], RunPython)
        self.assertEqual(
            [operation.name for operation in operations[1:] if isinstance(operation, DeleteModel)],
            [
                "AccessionExternalMapping",
                "Sample",
                "Annotation",
                "Assembly",
                "Accession",
            ],
        )
