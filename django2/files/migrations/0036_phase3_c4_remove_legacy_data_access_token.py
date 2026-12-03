from django.db import migrations


def require_c4_legacy_token_table_empty(apps, schema_editor):
    token_model = apps.get_model("files", "DataAccessToken")
    database_alias = schema_editor.connection.alias
    row_count = token_model._default_manager.using(database_alias).count()
    if row_count:
        raise RuntimeError(
            "C4 cannot remove the legacy data access token table while it "
            f"contains data: {token_model._meta.db_table}={row_count}."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("files", "0035_phase3_c3_remove_legacy_domain_entities"),
    ]

    operations = [
        migrations.RunPython(
            require_c4_legacy_token_table_empty,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.DeleteModel(name="DataAccessToken"),
    ]
