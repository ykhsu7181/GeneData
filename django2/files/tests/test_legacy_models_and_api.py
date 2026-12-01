from django.db import IntegrityError
from django.test import SimpleTestCase, TestCase, override_settings
from filemanager.urls import debug_urlpatterns
from rest_framework.test import APITestCase

from files.file_categories import FILE_CATEGORY_CHOICES
from files.models import (
    DataFile,
    FileType,
    Project,
)


class ProjectRoutingSmokeTest(SimpleTestCase):
    @override_settings(DEBUG=True)
    def test_debug_endpoint_route_exists_in_debug_mode(self):
        patterns = debug_urlpatterns()
        self.assertEqual(len(patterns), 1)
        self.assertEqual(str(patterns[0].pattern), 'gd/api/debug/')


class FileCategoryCompatibilityTestCase(TestCase):
    def test_coreblocks_category_in_choices(self):
        categories = [choice[0] for choice in FILE_CATEGORY_CHOICES]
        self.assertIn('coreBlocks', categories)

class DataWarehousePhaseOneModelTestCase(TestCase):
    def test_data_file_uses_file_path_as_phase_one_dedup_key(self):
        file_type = FileType.objects.create(
            name='GFF3',
            extension='gff3',
            code='gff3',
            category='annotation',
            format='gff3',
        )
        data_file = DataFile.objects.create(
            file_code='FILE-001',
            file_type=file_type,
            file_name='annotation.IR64.gff3',
            original_name='annotation.IR64.gff3',
            file_path='/tmp/annotation.IR64.gff3',
            file_size=123,
        )

        self.assertTrue(data_file.is_current)

        with self.assertRaises(IntegrityError):
            DataFile.objects.create(
                file_code='FILE-002',
                file_name='duplicate.gff3',
                file_path='/tmp/annotation.IR64.gff3',
            )

    def test_project_can_be_created_without_legacy_professional_entities(self):
        project = Project.objects.create(project_code='PRJ-001', project_name='Rice project')

        self.assertEqual(project.project_code, 'PRJ-001')


class PaginatedOverviewApiTestCase(APITestCase):
    def test_legacy_paginated_overview_is_archived(self):
        response = self.client.get('/gd/api/files/genome-files/paginated_overview/')

        self.assertEqual(response.status_code, 410)
        self.assertTrue(response.data['archived'])
