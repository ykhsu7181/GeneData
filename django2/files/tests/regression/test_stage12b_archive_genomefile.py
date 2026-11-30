from django.apps import apps
from django.test import TestCase


class FinalGenomeFileRetirementTests(TestCase):
    def assert_archived_response(self, response):
        self.assertEqual(response.status_code, 410)
        payload = response.json()
        self.assertTrue(payload["archived"])
        self.assertIn("GenomeFile", payload["message"])
        self.assertIn("DataFile", payload["message"])

    def test_genomefile_model_is_removed(self):
        with self.assertRaises(LookupError):
            apps.get_model("files", "GenomeFile")

    def test_genomefile_crud_and_download_urls_remain_410(self):
        responses = [
            self.client.get("/gd/api/files/genome-files/"),
            self.client.get("/gd/api/files/genome-files/987654/"),
            self.client.post("/gd/api/files/genome-files/", {"name": "blocked"}),
            self.client.patch(
                "/gd/api/files/genome-files/987654/",
                {"name": "blocked"},
                content_type="application/json",
            ),
            self.client.delete("/gd/api/files/genome-files/987654/"),
            self.client.get("/gd/api/files/genome-files/987654/download/"),
        ]

        for response in responses:
            self.assert_archived_response(response)
    def test_custom_and_admin_legacy_urls_remain_410(self):
        urls = [
            "/gd/api/files/download-transcriptome/",
            "/gd/api/files/transcriptome-types/",
            "/gd/api/files/genome-files/get_tes/",
            "/gd/api/files/genome-files/get_annotation_data/",
            "/gd/api/files/genome-files/paginated_overview/",
            "/gd/api/files/genome-files/categories/",
            "/gd/api/files/files/",
            "/gd/api/files/statistics/",
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assert_archived_response(self.client.get(url))
        self.assert_archived_response(self.client.post("/gd/api/files/rescan/"))
