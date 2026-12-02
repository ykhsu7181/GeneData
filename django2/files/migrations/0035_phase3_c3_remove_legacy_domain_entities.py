from django.db import migrations


LEGACY_MODELS = (
    "AccessionExternalMapping",
    "Sample",
    "Annotation",
    "Assembly",
    "Accession",
)


def require_c3_legacy_tables_empty(apps, schema_editor):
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
            "C3 cannot remove legacy professional entities while legacy tables "
            f"contain data: {details}."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("files", "0034_phase3_c2_remove_legacy_relations_and_dataset")
    ]

    operations = [
        migrations.RunPython(
            require_c3_legacy_tables_empty,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.DeleteModel(name="AccessionExternalMapping"),
        migrations.DeleteModel(name="Sample"),
        migrations.DeleteModel(name="Annotation"),
        migrations.DeleteModel(name="Assembly"),
        migrations.DeleteModel(name="Accession"),
    ]
