import importlib
from types import SimpleNamespace
from unittest.mock import Mock

from django.test import SimpleTestCase


class Phase3GateC1MigrationGuardTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.migration = importlib.import_module(
            "files.migrations.0033_phase3_c1_remove_transitional_fields"
        )

    def apps_with_legacy_only_count(self, count):
        queryset = Mock()
        queryset.count.return_value = count
        model = SimpleNamespace(objects=Mock())
        model.objects.filter.return_value = queryset
        apps = Mock()
        apps.get_model.return_value = model
        return apps, model

    def test_guard_allows_database_without_legacy_only_indexes(self):
        apps, model = self.apps_with_legacy_only_count(0)

        self.migration.require_annotation_asset_targets(apps, None)

        apps.get_model.assert_called_once_with("files", "AnnotationFeatureIndex")
        model.objects.filter.assert_called_once_with(annotation_asset__isnull=True)

    def test_guard_stops_before_deleting_legacy_only_indexes(self):
        apps, _model = self.apps_with_legacy_only_count(2)

        with self.assertRaisesMessage(RuntimeError, "2 row(s) have no annotation_asset target"):
            self.migration.require_annotation_asset_targets(apps, None)
