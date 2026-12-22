from django.db import migrations, models


def migrate_online_cv_marker(apps, schema_editor):
    Application = apps.get_model('applications', 'Application')
    Application.objects.filter(note='cv_online').update(
        cv_source='online',
        note='',
    )


def restore_online_cv_marker(apps, schema_editor):
    Application = apps.get_model('applications', 'Application')
    Application.objects.filter(cv_source='online', note='').update(note='cv_online')


class Migration(migrations.Migration):

    dependencies = [
        ('applications', '0002_applicationstatushistory'),
    ]

    operations = [
        migrations.AddField(
            model_name='application',
            name='cv_source',
            field=models.CharField(
                choices=[
                    ('upload', 'CV tải lên khi ứng tuyển'),
                    ('profile', 'CV file trong hồ sơ'),
                    ('online', 'CV trực tuyến'),
                ],
                default='upload',
                max_length=10,
            ),
        ),
        migrations.RunPython(
            migrate_online_cv_marker,
            restore_online_cv_marker,
        ),
    ]
