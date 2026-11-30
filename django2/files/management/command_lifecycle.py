"""Lifecycle classification for the small active ``files`` command surface."""

ACTIVE = "active"
COMMAND_LIFECYCLE = {
    "backfill_jbrowse_refname_aliases": ACTIVE,
    "backfill_datafile_sha256": ACTIVE,
    "build_annotation_feature_indexes": ACTIVE,
    "build_fasta_indexes": ACTIVE,
    "build_jbrowse_indexes": ACTIVE,
    "import_data_batch": ACTIVE,
    "validate_manual_files": ACTIVE,
}
