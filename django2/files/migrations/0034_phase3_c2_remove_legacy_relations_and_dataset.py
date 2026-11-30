from django.db import migrations


LEGACY_MODELS = (
    "DatasetAccession",
    "FileRelation",
    "DataAssetAccession",
    "DataAssetSample",
    "DataAssetAssembly",
    "DataAssetAnnotation",
    "Dataset",
)


def require_c2_legacy_tables_empty(apps, schema_editor):
    nonempty_tables = []
    database_alias = schema_editor.connection.alias
    for model_name in LEGACY_MODELS:
        model = apps.get_model("files", model_name)
        row_count = model._default_manager.using(database_alias).count()
        if row_count:
            nonempty_tables.append(f"{model._meta.db_table}={row_count}")

    if nonempty_tables:
        details = ", ".join(nonempty_tables)
        raise RuntimeError(
            "C2 cannot remove legacy relations or Dataset while legacy tables "
            f"contain data: {details}."
        )


class Migration(migrations.Migration):
    dependencies = [("files", "0033_phase3_c1_remove_transitional_fields")]

    operations = [
        migrations.RunPython(
            require_c2_legacy_tables_empty,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.DeleteModel(name="DatasetAccession"),
        migrations.DeleteModel(name="FileRelation"),
        migrations.DeleteModel(name="DataAssetAccession"),
        migrations.DeleteModel(name="DataAssetSample"),
        migrations.DeleteModel(name="DataAssetAssembly"),
        migrations.DeleteModel(name="DataAssetAnnotation"),
        migrations.DeleteModel(name="Dataset"),
    ]
