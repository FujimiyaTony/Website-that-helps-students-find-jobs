from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_cvprofile_cvexperience_cveducation_cvcertification'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='student',
            constraint=models.CheckConstraint(
                condition=models.Q(gpa__isnull=True) | (models.Q(gpa__gte=0) & models.Q(gpa__lte=4)),
                name='student_gpa_between_0_and_4',
            ),
        ),
        migrations.AddConstraint(
            model_name='student',
            constraint=models.CheckConstraint(
                condition=models.Q(graduation_year__isnull=True) | models.Q(graduation_year__gte=2000),
                name='student_graduation_year_gte_2000',
            ),
        ),
    ]
