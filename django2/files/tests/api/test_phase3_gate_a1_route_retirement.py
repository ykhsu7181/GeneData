from django.contrib import admin
from django.test import SimpleTestCase
from django.urls import Resolver404, resolve


class Phase3GateA1RouteRetirementTestCase(SimpleTestCase):
    retired_paths = (
        "/gd/api/v1/openapi.json",
        "/gd/api/files/accessions/IR64/",
        "/gd/api/files/assemblies/1/summary/",
        "/gd/api/files/assemblies/1/jbrowse-config/",
        "/gd/api/files/query/data-overview/",
        "/gd/api/files/data-files/1/detail/",
        "/gd/api/files/data-files/1/download/",
        "/gd/api/admin/session/",
        "/gd/api/manual_download/example.fa",
        "/docs/api/",
    )

    def test_legacy_business_routes_are_not_resolvable(self):
        for path in self.retired_paths:
            with self.subTest(path=path), self.assertRaises(Resolver404):
                resolve(path)

    def test_data_asset_browser_delivery_is_still_registered(self):
        match = resolve("/gd/api/files/browser-assets/1/")
        self.assertEqual(match.url_name, "jbrowse-browser-asset")

    def test_codonw_task_routes_remain_registered(self):
        match = resolve("/gd/api/files/codonw/status/task-1/")
        self.assertEqual(match.url_name, "codonw-status")

    def test_genomefile_archive_boundary_remains_registered(self):
        match = resolve("/gd/api/files/genome-files/1/")
        self.assertEqual(match.url_name, "genomefile-archive-detail")

    def test_legacy_warehouse_dashboard_is_retired(self):
        with self.assertRaises(Resolver404):
            resolve("/gd/api/warehouse/dashboard/")

    def test_legacy_accession_is_not_registered_in_django_admin(self):
        registered_model_names = {
            (model._meta.app_label, model._meta.model_name)
            for model in admin.site._registry
        }
        self.assertNotIn(("files", "accession"), registered_model_names)
