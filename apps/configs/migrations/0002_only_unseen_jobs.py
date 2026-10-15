# Generated: add only_unseen_jobs to JobAgentConfig

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('configs', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='jobagentconfig',
            name='only_unseen_jobs',
            field=models.BooleanField(
                default=True,
                help_text=(
                    'When True, skip ANY job_id ever recorded in '
                    'applied_jobs_tracking (any status: applied, failed, '
                    'needs_review, ...). Only never-seen jobs are attempted. '
                    'When False, retry jobs stuck in needs_review/failed.'
                ),
            ),
        ),
    ]
