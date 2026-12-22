from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_skill_student_skill_tags'),
        ('jobs', '0003_job_review_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='job',
            name='skill_tags',
            field=models.ManyToManyField(blank=True, related_name='jobs', to='accounts.skill'),
        ),
    ]
