import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from files.models import ContextEntity, DataAsset, DataFile, ExternalIdentifier, Project
from files.services.context_service import create_context, create_context_relation
from files.services.data_asset_registry_service import load_data_asset_registry
from files.services.data_asset_service import (
    AssetContextInput, AssetFileInput, AssetRelationInput, create_data_asset,
)
from files.services.external_identifier_service import add_external_identifier
from files.services.file_write_service import create_or_get_datafile_from_path
from files.services.import_log_service import current_code_commit
from files.services.ingestion.batch import (
    MANIFEST_ORDER, digest_file, load_batch_config, load_manifests, parse_bool,
    parse_metadata, parse_position, resolve_batch_file, sha256_file,
)
from files.services.project_service import create_project, get_project_role


class BatchConflict(ValueError):
    pass


class Command(BaseCommand):
    help = "Validate or apply one new-warehouse GeneData batch."

    def add_arguments(self, parser):
        parser.add_argument("--batch-dir", required=True)
        parser.add_argument("--username", required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--apply", action="store_true")
        parser.add_argument("--output-dir")

    def handle(self, *args, **options):
        started = datetime.now().isoformat(timespec="seconds")
        batch_dir = Path(options["batch_dir"]).resolve()
        config_path = batch_dir / "batch.yaml"
        if not config_path.is_file() or not (batch_dir / "metadata").is_dir() or not (batch_dir / "files").is_dir():
            raise CommandError("batch directory must contain batch.yaml, metadata/, and files/")
        try:
            actor = get_user_model().objects.get(username=options["username"], is_active=True)
            config = load_batch_config(config_path)
            manifests = load_manifests(batch_dir)
        except (get_user_model().DoesNotExist, ValueError) as exc:
            raise CommandError(str(exc)) from exc

        output = Path(options["output_dir"] or batch_dir / "reports").resolve()
        output.mkdir(parents=True, exist_ok=True)
        error = ""
        conflict = False
        counts = {}
        try:
            counts = self._transactional_run(batch_dir, manifests, actor, rollback=True)
            if options["apply"]:
                counts = self._transactional_run(batch_dir, manifests, actor, rollback=False)
        except Exception as exc:
            error = str(exc)
            conflict = isinstance(exc, BatchConflict)
        self._write_reports(output, batch_dir, config, manifests, counts, error, conflict, options["dry_run"], started)
        self.stdout.write(f"READY_TO_IMPORT={'NO' if error else 'YES'}")
        self.stdout.write(f"reports={output}")
        if error:
            raise CommandError(f"Batch rejected; database changes rolled back: {error}")

    def _transactional_run(self, batch_dir, manifests, actor, *, rollback):
        with transaction.atomic():
            counts = self._execute(batch_dir, manifests, actor)
            if rollback:
                transaction.set_rollback(True)
            return counts

    def _execute(self, batch_dir, manifests, actor):
        registry = load_data_asset_registry()
        self._reject_duplicate_rows(manifests)
        counts = {name: {"rows": len(item["rows"]), "created": 0, "reused": 0} for name, item in manifests.items()}
        projects, contexts, files, assets = {}, {}, {}, {}

        for row in self._rows(manifests, "projects"):
            code = self._required(row, "project_code", "projects")
            project = Project.objects.filter(project_code=code).first()
            expected = (row["project_name"], row["description"])
            if project:
                if (project.project_name or "", project.description or "") != expected:
                    raise BatchConflict(f"project {code}: existing content differs")
                counts["projects"]["reused"] += 1
            else:
                project = create_project(creator=actor, project_code=code, project_name=row["project_name"], description=row["description"])
                counts["projects"]["created"] += 1
            projects[code] = project

        for row in self._rows(manifests, "contexts"):
            code = self._required(row, "context_code", "contexts")
            project = self._lookup(projects, Project, "project_code", row["project_code"], f"context {code} project")
            metadata = parse_metadata(row["metadata_json"], f"context {code}")
            context = ContextEntity.objects.filter(context_code=code).first()
            expected = (project.pk, row["context_type_key"], row["profile_key"], row["name"], row["description"], metadata)
            if context:
                self._require_target_edit(context, actor, f"context {code}")
                profile = registry.resolve_current_context_profile(
                    row["context_type_key"], row["profile_key"]
                )
                actual = (context.project_id, context.context_type_key, context.profile_key, context.name, context.description, context.metadata)
                if actual != expected:
                    raise BatchConflict(f"context {code}: existing content differs")
                if (context.schema_version, context.schema_digest) != (
                    profile.schema_version, profile.schema_digest
                ):
                    raise BatchConflict(f"context {code}: existing Registry snapshot is not current")
                counts["contexts"]["reused"] += 1
            else:
                context = create_context(context_code=code, project=project, context_type_key=row["context_type_key"], profile_key=row["profile_key"], actor=actor, metadata=metadata, name=row["name"], description=row["description"], registry=registry)
                counts["contexts"]["created"] += 1
            contexts[code] = context

        for row in self._rows(manifests, "context_relations"):
            source = self._lookup(contexts, ContextEntity, "context_code", row["source_context_code"], "source context")
            target = self._lookup(contexts, ContextEntity, "context_code", row["target_context_code"], "target context")
            existing = source.outgoing_context_relations.filter(target_context=target, relation_type=row["relation_type"]).first()
            if existing:
                counts["context_relations"]["reused"] += 1
            else:
                create_context_relation(source_context=source, target_context=target, relation_type=row["relation_type"], actor=actor, registry=registry)
                counts["context_relations"]["created"] += 1

        seen_file_keys = set()
        for row in self._rows(manifests, "files"):
            key = self._required(row, "file_key", "files")
            if key in seen_file_keys:
                raise BatchConflict(f"file_key {key}: duplicate")
            seen_file_keys.add(key)
            path = resolve_batch_file(batch_dir, row["relative_path"])
            if not path.is_file():
                raise ValueError(f"file {key}: missing physical file")
            actual_sha = sha256_file(path)
            if not row["sha256"] or actual_sha.lower() != row["sha256"].lower():
                raise ValueError(f"file {key}: sha256 mismatch")
            if row["md5"] and digest_file(path, "md5").lower() != row["md5"].lower():
                raise ValueError(f"file {key}: md5 mismatch")
            existing = DataFile.objects.filter(file_path=str(path)).first()
            if existing and existing.sha256 and existing.sha256.lower() != actual_sha.lower():
                raise BatchConflict(f"file {key}: existing DataFile checksum differs")
            if existing and row["md5"] and existing.md5 and existing.md5.lower() != row["md5"].lower():
                raise BatchConflict(f"file {key}: existing DataFile md5 differs")
            if existing and (
                existing.file_name != path.name
                or (existing.file_size is not None and existing.file_size != path.stat().st_size)
                or (existing.description or "") != row["description"]
            ):
                raise BatchConflict(f"file {key}: existing DataFile content differs")
            data_file, created, reused, _ = create_or_get_datafile_from_path(file_path=str(path), file_name=path.name, file_size=path.stat().st_size, md5=row["md5"] or None, description=row["description"])
            if not data_file.sha256:
                data_file.sha256 = actual_sha
                data_file.save(update_fields=["sha256", "updated_at"])
            counts["files"]["created" if created else "reused"] += 1
            files[key] = data_file

        asset_files, asset_contexts, asset_relations = defaultdict(list), defaultdict(list), defaultdict(list)
        for row in self._rows(manifests, "asset_files"):
            asset_files[row["asset_code"]].append(AssetFileInput(self._lookup(files, DataFile, "file_code", row["file_key"], "file_key"), row["file_role"], parse_position(row["position"], "asset_files"), parse_bool(row["is_primary"], "asset_files")))
        for row in self._rows(manifests, "asset_contexts"):
            asset_contexts[row["asset_code"]].append(AssetContextInput(self._lookup(contexts, ContextEntity, "context_code", row["context_code"], "asset context"), row["relation_type"], parse_position(row["position"], "asset_contexts")))

        asset_rows = {}
        for row in self._rows(manifests, "assets"):
            code = self._required(row, "asset_code", "assets")
            if code in asset_rows:
                raise BatchConflict(f"asset_code {code}: duplicate")
            asset_rows[code] = row
        referenced_sources = set(asset_files) | set(asset_contexts) | {
            row["source_asset_code"] for row in self._rows(manifests, "asset_relations")
        }
        undeclared = sorted(referenced_sources - set(asset_rows))
        if undeclared:
            raise BatchConflict(
                "relationship manifests reference assets missing from assets.tsv: "
                + ", ".join(undeclared)
            )
        pending = dict(asset_rows)
        while pending:
            progressed = False
            for code, row in list(pending.items()):
                relation_rows = [item for item in self._rows(manifests, "asset_relations") if item["source_asset_code"] == code]
                if any(item["target_asset_code"] not in assets and not DataAsset.objects.filter(asset_code=item["target_asset_code"]).exists() for item in relation_rows):
                    continue
                project = self._lookup(projects, Project, "project_code", row["project_code"], f"asset {code} project")
                metadata = parse_metadata(row["metadata_json"], f"asset {code}")
                relations = [AssetRelationInput(self._lookup(assets, DataAsset, "asset_code", item["target_asset_code"], "target asset"), item["relation_type"]) for item in relation_rows]
                existing = DataAsset.objects.filter(asset_code=code).first()
                if existing:
                    self._require_target_edit(existing, actor, f"asset {code}")
                    self._assert_asset(existing, project, row, metadata, asset_files[code], asset_contexts[code], relations, registry)
                    counts["assets"]["reused"] += 1
                    relation_count_key = "reused"
                else:
                    existing = create_data_asset(asset_code=code, project=project, data_type_key=row["data_type_key"], profile_key=row["profile_key"], created_by=actor, metadata=metadata, file_memberships=asset_files[code], context_links=asset_contexts[code], asset_relations=relations, name=row["name"], version=row["version"] or None, description=row["description"], visibility=row["visibility"], registry=registry)
                    counts["assets"]["created"] += 1
                    relation_count_key = "created"
                if "asset_files" in counts:
                    counts["asset_files"][relation_count_key] += len(asset_files[code])
                if "asset_contexts" in counts:
                    counts["asset_contexts"][relation_count_key] += len(asset_contexts[code])
                if "asset_relations" in counts:
                    counts["asset_relations"][relation_count_key] += len(relations)
                assets[code] = existing
                del pending[code]
                progressed = True
            if not progressed:
                raise BatchConflict("asset_relations contain missing targets or a dependency cycle")

        for row in self._rows(manifests, "external_identifiers"):
            kind, code = row["target_kind"], row["target_code"]
            target = self._target(kind, code, projects, assets, contexts)
            namespace = registry.resolve_current_namespace(row["namespace_key"])
            normalized = namespace.normalize(row["display_value"])
            existing = ExternalIdentifier.objects.filter(namespace_key=namespace.key, normalized_value=normalized).first()
            if existing:
                field = {"project": "project_id", "data_asset": "asset_id", "context": "context_id"}[kind]
                if getattr(existing, field) != target.pk:
                    raise BatchConflict(f"external identifier {namespace.key}:{normalized} belongs to another target")
                counts["external_identifiers"]["reused"] += 1
            else:
                kwargs = {"project": None, "asset": None, "context": None}
                kwargs[{"project": "project", "data_asset": "asset", "context": "context"}[kind]] = target
                add_external_identifier(namespace_key=namespace.key, display_value=row["display_value"], actor=actor, registry=registry, **kwargs)
                counts["external_identifiers"]["created"] += 1
        return counts

    @staticmethod
    def _rows(manifests, name):
        return manifests.get(name, {}).get("rows", [])

    @staticmethod
    def _required(row, key, manifest):
        value = row.get(key, "")
        if not value:
            raise ValueError(f"{manifest}: {key} is required")
        return value

    @staticmethod
    def _lookup(cache, model, field, value, label):
        if value in cache:
            return cache[value]
        obj = model.objects.filter(**{field: value}).first()
        if not obj:
            raise ValueError(f"{label}: {value} not found")
        return obj

    @staticmethod
    def _target(kind, code, projects, assets, contexts):
        mapping = {"project": (projects, Project, "project_code"), "data_asset": (assets, DataAsset, "asset_code"), "context": (contexts, ContextEntity, "context_code")}
        if kind not in mapping:
            raise ValueError("target_kind must be project, data_asset, or context")
        cache, model, field = mapping[kind]
        return Command._lookup(cache, model, field, code, kind)

    @staticmethod
    def _require_target_edit(target, actor, label):
        role = get_project_role(project=target.project, user=actor)
        if role in {"owner", "manager"}:
            return
        if role == "contributor" and target.created_by_id == actor.pk:
            return
        raise BatchConflict(f"{label}: actor is not allowed to reuse this target")

    @staticmethod
    def _reject_duplicate_rows(manifests):
        identities = {
            "projects": ("project_code",),
            "contexts": ("context_code",),
            "context_relations": ("source_context_code", "relation_type", "target_context_code"),
            "files": ("file_key",),
            "assets": ("asset_code",),
            "asset_files": ("asset_code", "file_key"),
            "asset_contexts": ("asset_code", "context_code", "relation_type"),
            "asset_relations": ("source_asset_code", "relation_type", "target_asset_code"),
            "external_identifiers": ("target_kind", "target_code", "namespace_key", "display_value"),
        }
        for name, fields in identities.items():
            seen = set()
            for number, row in enumerate(Command._rows(manifests, name), 2):
                identity = tuple(row.get(field, "") for field in fields)
                if identity in seen:
                    raise BatchConflict(f"{name}.tsv line {number}: duplicate business key")
                seen.add(identity)

    @staticmethod
    def _assert_asset(asset, project, row, metadata, files, contexts, relations, registry):
        profile = registry.resolve_current_asset_profile(
            row["data_type_key"], row["profile_key"]
        )
        scalar = (asset.project_id, asset.data_type_key, asset.profile_key, asset.name, asset.version or "", asset.visibility, asset.description, asset.metadata)
        expected = (project.pk, row["data_type_key"], row["profile_key"], row["name"], row["version"], row["visibility"], row["description"], metadata)
        file_rows = {(item.data_file.pk, item.file_role, item.position, item.is_primary) for item in files}
        current_files = set(asset.file_memberships.values_list("data_file_id", "file_role", "position", "is_primary"))
        context_rows = {(item.context.pk, item.relation_type, item.position) for item in contexts}
        current_contexts = set(asset.context_links.values_list("context_id", "relation_type", "position"))
        relation_rows = {(item.target_asset.pk, item.relation_type) for item in relations}
        current_relations = set(asset.outgoing_asset_relations.values_list("target_asset_id", "relation_type"))
        if scalar != expected or file_rows != current_files or context_rows != current_contexts or relation_rows != current_relations:
            raise BatchConflict(f"asset {asset.asset_code}: existing content differs")
        if (asset.schema_version, asset.schema_digest) != (
            profile.schema_version, profile.schema_digest
        ):
            raise BatchConflict(
                f"asset {asset.asset_code}: existing Registry snapshot is not current"
            )

    @staticmethod
    def _write_reports(output, batch_dir, config, manifests, counts, error, conflict, dry_run, started):
        summary = {"batch_id": config["batch_id"], "source": config["source"], "source_version": config["source_version"], "code_commit": current_code_commit(), "started_at": started, "finished_at": datetime.now().isoformat(timespec="seconds"), "dry_run": dry_run, "ready_to_import": "NO" if error else "YES", "applied": not dry_run and not error, "error_count": int(bool(error) and not conflict), "conflict_count": int(conflict)}
        (output / "batch_summary.txt").write_text("\n".join(f"{key}: {value}" for key, value in summary.items()) + "\n", encoding="utf-8")
        with (output / "batch_errors.tsv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t"); writer.writerow(["message"])
            if error and not conflict: writer.writerow([error])
        with (output / "batch_conflicts.tsv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t"); writer.writerow(["message"])
            if conflict: writer.writerow([error])
        with (output / "batch_plan.tsv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t"); writer.writerow(["order", "manifest", "rows", "created", "reused"])
            for order, name in enumerate(MANIFEST_ORDER, 1):
                if name in manifests: writer.writerow([order, name, len(manifests[name]["rows"]), counts.get(name, {}).get("created", 0), counts.get(name, {}).get("reused", 0)])
        with (output / "batch_manifest_checksums.tsv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t"); writer.writerow(["manifest", "sha256"]); writer.writerow(["batch.yaml", sha256_file(batch_dir / "batch.yaml")])
            for name in MANIFEST_ORDER:
                if name in manifests: writer.writerow([f"metadata/{name}.tsv", sha256_file(manifests[name]["path"])])
