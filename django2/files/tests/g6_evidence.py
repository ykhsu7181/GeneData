"""Test-only evidence helpers for ADR-005 Gate E / G6.

This module deliberately lives under ``files.tests``.  It may inspect the
test database and write sanitized evidence, but it must never create or alter
business objects.
"""

import hashlib
import os
import re
from pathlib import Path


RETIRED_TABLES = frozenset({
    "accession",
    "accession_external_mapping",
    "annotation",
    "assembly",
    "data_access_token",
    "data_asset_accession",
    "data_asset_annotation",
    "data_asset_assembly",
    "data_asset_sample",
    "dataset",
    "dataset_accession",
    "file_relation",
    "files_genomefile",
    "sample",
})

_TABLE_REFERENCE = re.compile(
    r"\b(?:from|join|update|insert\s+into|delete\s+from|describe)\s+"
    r"(?P<table>(?:`[^`]+`|[A-Za-z_][A-Za-z0-9_]*)(?:\."
    r"(?:`[^`]+`|[A-Za-z_][A-Za-z0-9_]*))?)",
    re.IGNORECASE,
)
_SENSITIVE = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9_]+|BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|"
    r"Authorization:\s*Bearer\s+[A-Za-z0-9._~-]+|"
    r"(?:mysql(?:\+pymysql)?|postgres(?:ql)?)://[^\s]+@|"
    r"(?:DJANGO_SECRET_KEY|GENEDATA_DB_PASSWORD|MYSQL_PWD)\s*=\s*\S+)",
    re.IGNORECASE,
)
_PROTECTED_ROOTS = (
    "/home/labuser/rdcheng/gd/manual_files",
    "/home/labuser/rdcheng/gd",
    "/var/backups/genedata-legacy",
    "d:\\gene_manage_system\\gene_manage_system",
)
_ACCESSION = re.compile(
    r"\b(?:PRJ[A-Z]{2}\d+|SAM[A-Z]+\d+|SR[PRSX]\d+|GC[AF]_\d+\.\d+)\b"
)
_ALLOWED_ACCESSIONS = frozenset({
    "PRJNA9000001",
    "SAMN90000001",
    "SRP9000001",
    "SRS9000001",
    "SRX9000001",
    "SRR9000001",
    "GCA_900000001.1",
})
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def extract_sql_tables(sql):
    """Return exact normalized table identifiers referenced by one SQL string."""
    tables = set()
    for match in _TABLE_REFERENCE.finditer(str(sql or "")):
        table = match.group("table").split(".")[-1].strip("`").lower()
        tables.add(table)
    return tables


def runtime_table_rows(captured_by_surface):
    rows = []
    for surface, queries in sorted(captured_by_surface.items()):
        tables = set()
        for query in queries:
            tables.update(extract_sql_tables(query.get("sql", "")))
        rows.extend((surface, table) for table in sorted(tables))
    return rows


def retired_runtime_tables(captured_by_surface):
    return {
        (surface, table)
        for surface, table in runtime_table_rows(captured_by_surface)
        if table in RETIRED_TABLES
    }


def evidence_policy_violations(content):
    value = str(content or "")
    lowered = value.lower()
    violations = []
    if _SENSITIVE.search(value):
        violations.append("sensitive_value")
    if any(root in lowered for root in _PROTECTED_ROOTS):
        violations.append("protected_path")
    unexpected = sorted(set(_ACCESSION.findall(value)) - _ALLOWED_ACCESSIONS)
    if unexpected:
        violations.append("unexpected_accession:" + ",".join(unexpected))
    if _EMAIL.search(value):
        violations.append("email_address")
    return tuple(violations)


class G6EvidenceRecorder:
    """Atomic, test-only writer enabled by ``GENEDATA_G6_EVIDENCE_DIR``."""

    def __init__(self, evidence_dir=None, *, temp_root=None):
        configured = evidence_dir or os.environ.get("GENEDATA_G6_EVIDENCE_DIR", "")
        self.directory = Path(configured).resolve() if configured else None
        self.temp_root = Path(temp_root).resolve() if temp_root else None
        if self.directory:
            self.directory.mkdir(parents=True, exist_ok=True)

    @property
    def enabled(self):
        return self.directory is not None

    def write_text(self, name, content):
        if not self.enabled:
            return
        target = self._target(name)
        normalized = self._normalize(str(content))
        violations = evidence_policy_violations(normalized)
        if violations:
            raise ValueError(
                f"Unsafe value rejected from G6 evidence {name}: {', '.join(violations)}"
            )
        temporary = target.with_name(f"{target.name}.tmp")
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(normalized)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(target)

    def write_tsv(self, name, headers, rows):
        headers = tuple(str(item) for item in headers)
        if not headers or any(not header for header in headers) or len(headers) != len(set(headers)):
            raise ValueError("G6 evidence TSV headers must be non-empty and unique.")
        lines = ["\t".join(str(item) for item in headers)]
        for row in rows:
            values = [str(item).replace("\t", " ").replace("\n", " ") for item in row]
            if len(values) != len(headers):
                raise ValueError(f"G6 evidence TSV row width differs for {name}.")
            lines.append("\t".join(values))
        self.write_text(name, "\n".join(lines) + "\n")

    def write_checksums(self):
        if not self.enabled:
            return
        rows = []
        for path in sorted(self.directory.iterdir(), key=lambda item: item.name):
            if not path.is_file() or path.name in {"SHA256SUMS"} or path.name.endswith(".tmp"):
                continue
            rows.append(f"{_sha256(path)}  {path.name}")
        self.write_text("SHA256SUMS", "\n".join(rows) + "\n")

    def assert_safe(self, required_names=()):
        if not self.enabled:
            return
        missing = sorted(set(required_names) - {path.name for path in self.directory.iterdir()})
        if missing:
            raise AssertionError(f"Missing G6 evidence files: {', '.join(missing)}")
        leftovers = sorted(path.name for path in self.directory.glob("*.tmp"))
        if leftovers:
            raise AssertionError(f"Temporary G6 evidence files remain: {', '.join(leftovers)}")
        for path in self.directory.iterdir():
            if path.is_file():
                violations = evidence_policy_violations(path.read_text(encoding="utf-8"))
                if violations:
                    raise AssertionError(
                        f"Unsafe value found in G6 evidence {path.name}: {', '.join(violations)}"
                    )

    def _target(self, name):
        if Path(name).name != name or name in {"", ".", ".."}:
            raise ValueError("G6 evidence names must be plain file names.")
        return self.directory / name

    def _normalize(self, value):
        normalized = value.replace("\r\n", "\n").replace("\r", "\n")
        if self.temp_root:
            candidates = {str(self.temp_root), self.temp_root.as_posix()}
            for candidate in sorted(candidates, key=len, reverse=True):
                normalized = normalized.replace(candidate, "<G6_TEMP_ROOT>")
            normalized = normalized.replace("<G6_TEMP_ROOT>\\", "<G6_TEMP_ROOT>/")
        return normalized


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
