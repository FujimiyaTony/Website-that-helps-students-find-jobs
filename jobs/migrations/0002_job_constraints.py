from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0001_initial'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='job',
            constraint=models.CheckConstraint(
                condition=models.Q(salary_min__isnull=True) | models.Q(salary_min__gte=0),
                name='job_salary_min_non_negative',
            ),
        ),
        migrations.AddConstraint(
            model_name='job',
            constraint=models.CheckConstraint(
                condition=models.Q(salary_max__isnull=True) | models.Q(salary_max__gte=0),
                name='job_salary_max_non_negative',
            ),
        ),
        migrations.AddConstraint(
            model_name='job',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(salary_min__isnull=True)
                    | models.Q(salary_max__isnull=True)
                    | models.Q(salary_min__lte=models.F('salary_max'))
                ),
                name='job_salary_range_valid',
            ),
        ),
        migrations.AddConstraint(
            model_name='job',
            constraint=models.CheckConstraint(
                condition=models.Q(slots__gte=1),
                name='job_slots_gte_1',
            ),
        ),
    ]
