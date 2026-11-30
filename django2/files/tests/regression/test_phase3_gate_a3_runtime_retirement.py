import ast
from pathlib import Path

from django.core.management import get_commands
from django.test import SimpleTestCase

from files.management.command_lifecycle import ACTIVE, COMMAND_LIFECYCLE


FILES_ROOT = Path(__file__).resolve().parents[2]
ACTIVE_COMMANDS = {
    "backfill_datafile_sha256",
    "backfill_jbrowse_refname_aliases",
    "build_annotation_feature_indexes",
    "build_fasta_indexes",
    "build_jbrowse_indexes",
    "import_data_batch",
    "validate_manual_files",
}
RETIRED_RUNTIME_PATHS = {
    "accession_api_views.py",
    "assembly_api_views.py",
    "dashboard_views.py",
    "datafile_api_views.py",
    "download_views.py",
    "jbrowse_api_views.py",
    "query_views.py",
    "serializers.py",
    "views.py",
}
RETIRED_MODEL_IMPORTS = {
    "Accession",
    "AccessionExternalMapping",
    "Annotation",
    "Assembly",
    "DataAccessToken",
    "DataAssetAccession",
    "DataAssetAnnotation",
    "DataAssetAssembly",
    "DataAssetSample",
    "Dataset",
    "DatasetAccession",
    "FileRelation",
    "Sample",
}


class Phase3GateA3RuntimeRetirementTests(SimpleTestCase):
    def test_files_command_help_surface_contains_only_active_commands(self):
        files_commands = {
            name for name, provider in get_commands().items() if provider == "files"
        }

        self.assertEqual(files_commands, ACTIVE_COMMANDS)
        self.assertEqual(COMMAND_LIFECYCLE, {name: ACTIVE for name in ACTIVE_COMMANDS})

    def test_unregistered_legacy_view_and_api_modules_are_removed(self):
        existing = {
            relative
            for relative in RETIRED_RUNTIME_PATHS
            if (FILES_ROOT / relative).exists()
        }

        self.assertEqual(existing, set())
        self.assertEqual(list((FILES_ROOT / "api_v1").glob("*.py")), [])

    def test_active_services_and_commands_do_not_import_retired_models(self):
        source_paths = list((FILES_ROOT / "services").rglob("*.py"))
        source_paths.extend((FILES_ROOT / "management" / "commands").glob("*.py"))
        offenders = {}
        for path in source_paths:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            imported = {
                alias.name
                for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom)
                and node.module == "files.models"
                for alias in node.names
            }
            retired = imported & RETIRED_MODEL_IMPORTS
            if retired:
                offenders[str(path.relative_to(FILES_ROOT))] = sorted(retired)

        self.assertEqual(offenders, {})
