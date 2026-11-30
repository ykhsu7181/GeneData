"""Parsing and filesystem validation for the unique new-warehouse batch entry."""

import csv
import hashlib
import json
from pathlib import Path


MANIFEST_SPECS = {
    "projects": {"project_code", "project_name", "description"},
    "contexts": {"context_code", "project_code", "context_type_key", "profile_key", "name", "description", "metadata_json"},
    "context_relations": {"source_context_code", "relation_type", "target_context_code"},
    "files": {"file_key", "relative_path", "sha256", "md5", "description"},
    "assets": {"asset_code", "project_code", "data_type_key", "profile_key", "name", "version", "visibility", "description", "metadata_json"},
    "asset_files": {"asset_code", "file_key", "file_role", "position", "is_primary"},
    "asset_contexts": {"asset_code", "context_code", "relation_type", "position"},
    "asset_relations": {"source_asset_code", "relation_type", "target_asset_code"},
    "external_identifiers": {"target_kind", "target_code", "namespace_key", "display_value"},
}
MANIFEST_ORDER = tuple(MANIFEST_SPECS)


def load_batch_config(path):
    values = {}
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("-", "{", "[")) or ":" not in line:
            raise ValueError(f"batch.yaml line {number}: only flat key: value entries are supported")
        key, value = (part.strip() for part in line.split(":", 1))
        if key not in {"batch_id", "source", "source_version", "description"} or key in values:
            raise ValueError(f"batch.yaml line {number}: unknown or duplicate key")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        values[key] = value
    missing = {"batch_id", "source", "source_version"} - set(values)
    if missing:
        raise ValueError(f"batch.yaml missing keys: {', '.join(sorted(missing))}")
    return values


def load_manifests(batch_dir):
    metadata = Path(batch_dir) / "metadata"
    unknown = sorted(path.name for path in metadata.glob("*.tsv") if path.stem not in MANIFEST_SPECS)
    if unknown:
        raise ValueError(f"unknown manifests: {', '.join(unknown)}")
    manifests = {}
    for name in MANIFEST_ORDER:
        path = metadata / f"{name}.tsv"
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            fields = reader.fieldnames or []
            if len(fields) != len(set(fields)):
                raise ValueError(f"{name}.tsv: duplicate header")
            missing = MANIFEST_SPECS[name] - set(fields)
            if missing:
                raise ValueError(f"{name}.tsv missing columns: {', '.join(sorted(missing))}")
            rows = [{key: (value or "").strip() for key, value in row.items()} for row in reader]
        manifests[name] = {"path": path, "rows": rows}
    return manifests


def parse_metadata(value, identity):
    try:
        parsed = json.loads(value or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"{identity}: metadata_json is invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{identity}: metadata_json must be a JSON object")
    return parsed


def parse_position(value, identity):
    try:
        position = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{identity}: position must be a non-negative integer") from exc
    if position < 0:
        raise ValueError(f"{identity}: position must be a non-negative integer")
    return position


def parse_bool(value, identity):
    normalized = str(value).lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"{identity}: is_primary must be true or false")
    return normalized == "true"


def resolve_batch_file(batch_dir, relative_path):
    path = Path(relative_path)
    if path.is_absolute():
        raise ValueError("relative_path must not be absolute")
    root = (Path(batch_dir) / "files").resolve()
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("relative_path escapes the batch files directory")
    return resolved


def digest_file(path, algorithm="sha256"):
    digest = hashlib.new(algorithm)
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path):
    return digest_file(path, "sha256")
