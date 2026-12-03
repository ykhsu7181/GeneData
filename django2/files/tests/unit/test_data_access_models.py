from django.core.exceptions import FieldDoesNotExist
from django.test import TestCase

from files.models import DataFile


class DataAccessModelTests(TestCase):
    def test_datafile_keeps_availability_guard_and_removes_legacy_policy_fields(self):
        data_file = DataFile.objects.create(
            file_code='DF_ACCESS_DEFAULTS',
            file_name='defaults.fasta',
            file_path='/not/published/defaults.fasta',
        )

        self.assertEqual(data_file.availability_status, DataFile.AVAILABILITY_BLOCKED)
        self.assertIsNone(data_file.content_version)
        for field_name in (
            'dataset',
            'access_level',
            'publication_status',
            'published_at',
            'published_by',
        ):
            with self.subTest(field_name=field_name):
                with self.assertRaises(FieldDoesNotExist):
                    DataFile._meta.get_field(field_name)

    def test_content_version_uses_verified_sha256_shape(self):
        digest = 'a' * 64
        data_file = DataFile(sha256=digest.upper())

        self.assertEqual(data_file.content_version, f'sha256:{digest}')

    def test_content_version_rejects_non_hex_digest(self):
        self.assertIsNone(DataFile(sha256='z' * 64).content_version)
