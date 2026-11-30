import importlib
from types import SimpleNamespace
from unittest.mock import Mock

from django.db.migrations import DeleteModel, RunPython
from django.test import SimpleTestCase


class Phase3GateC2MigrationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.migration = importlib.import_module(
            "files.migrations.0034_phase3_c2_remove_legacy_relations_and_dataset"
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
            "DatasetAccession": "dataset_accession",
            "FileRelation": "file_relation",
            "DataAssetAccession": "data_asset_accession",
            "DataAssetSample": "data_asset_sample",
            "DataAssetAssembly": "data_asset_assembly",
            "DataAssetAnnotation": "data_asset_annotation",
            "Dataset": "dataset",
        }
        return names[model_name]

    def test_guard_allows_empty_legacy_tables(self):
        apps, models, schema_editor = self.apps_with_counts()

        self.migration.require_c2_legacy_tables_empty(apps, schema_editor)

        self.assertEqual(apps.get_model.call_count, len(self.migration.LEGACY_MODELS))
        for model in models.values():
            model._default_manager.using.assert_called_once_with("migration_database")
            model._default_manager.count.assert_called_once_with()

    def test_guard_reports_every_nonempty_legacy_table(self):
        apps, _models, schema_editor = self.apps_with_counts(
            Dataset=2,
            FileRelation=5,
        )

        with self.assertRaises(RuntimeError) as raised:
            self.migration.require_c2_legacy_tables_empty(apps, schema_editor)

        message = str(raised.exception)
        self.assertIn("dataset=2", message)
        self.assertIn("file_relation=5", message)

    def test_delete_order_keeps_dataset_last(self):
        operations = self.migration.Migration.operations

        self.assertEqual(len(operations), 8)
        self.assertIsInstance(operations[0], RunPython)
        self.assertEqual(
            [operation.name for operation in operations[1:] if isinstance(operation, DeleteModel)],
            [
                "DatasetAccession",
                "FileRelation",
                "DataAssetAccession",
                "DataAssetSample",
                "DataAssetAssembly",
                "DataAssetAnnotation",
                "Dataset",
            ],
        )
