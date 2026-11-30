from django.db import migrations, models
import django.db.models.deletion


def require_annotation_asset_targets(apps, schema_editor):
    annotation_feature_index = apps.get_model("files", "AnnotationFeatureIndex")
    legacy_only_count = annotation_feature_index.objects.filter(
        annotation_asset__isnull=True
    ).count()
    if legacy_only_count:
        raise RuntimeError(
            "C1 cannot remove AnnotationFeatureIndex.annotation: "
            f"{legacy_only_count} row(s) have no annotation_asset target."
        )


class Migration(migrations.Migration):
    dependencies = [("files", "0032_annotationfeatureindex_annotation_asset")]

    operations = [
        migrations.RunPython(
            require_annotation_asset_targets,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.RemoveConstraint(
            model_name="annotationfeatureindex",
            name="annotation_index_single_target",
        ),
        migrations.RemoveField(
            model_name="annotationfeatureindex",
            name="annotation",
        ),
        migrations.AlterField(
            model_name="annotationfeatureindex",
            name="annotation_asset",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="annotation_feature_index",
                to="files.dataasset",
            ),
        ),
        migrations.RemoveField(
            model_name="datafile",
            name="dataset",
        ),
        migrations.RemoveField(
            model_name="datafile",
            name="access_level",
        ),
        migrations.RemoveField(
            model_name="datafile",
            name="publication_status",
        ),
        migrations.RemoveField(
            model_name="datafile",
            name="published_at",
        ),
        migrations.RemoveField(
            model_name="datafile",
            name="published_by",
        ),
        migrations.RemoveField(
            model_name="project",
            name="owner",
        ),
    ]
