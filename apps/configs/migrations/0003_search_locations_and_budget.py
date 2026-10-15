from django.db import migrations, models


def populate_legacy_location(apps, schema_editor):
    JobAgentConfig = apps.get_model("configs", "JobAgentConfig")
    for config in JobAgentConfig.objects.all():
        if not config.locations:
            config.locations = [config.location] if config.location else []
            config.save(update_fields=["locations"])


class Migration(migrations.Migration):

    dependencies = [
        ("configs", "0002_only_unseen_jobs"),
    ]

    operations = [
        migrations.AddField(
            model_name="jobagentconfig",
            name="locations",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text=(
                    "Locations to search. Leave empty to use the legacy "
                    "location. Only add regions where the candidate can "
                    "legitimately work."
                ),
            ),
        ),
        migrations.AddField(
            model_name="jobagentconfig",
            name="max_search_combinations_per_run",
            field=models.PositiveIntegerField(
                default=40,
                help_text="Maximum keyword × location searches in one run.",
            ),
        ),
        migrations.RunPython(populate_legacy_location, migrations.RunPython.noop),
    ]
