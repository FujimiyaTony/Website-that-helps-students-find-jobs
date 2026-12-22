import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('applications', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ApplicationStatusHistory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('from_status', models.CharField(blank=True, choices=[('pending', 'Chờ xem xét'), ('reviewing', 'Đang xem xét'), ('interview', 'Mời phỏng vấn'), ('accepted', 'Đã chấp nhận'), ('rejected', 'Từ chối')], max_length=15)),
                ('to_status', models.CharField(choices=[('pending', 'Chờ xem xét'), ('reviewing', 'Đang xem xét'), ('interview', 'Mời phỏng vấn'), ('accepted', 'Đã chấp nhận'), ('rejected', 'Từ chối')], max_length=15)),
                ('note', models.TextField(blank=True)),
                ('changed_at', models.DateTimeField(auto_now_add=True)),
                ('application', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='status_history', to='applications.application')),
                ('changed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='application_status_changes', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-changed_at'],
                'indexes': [models.Index(fields=['application', '-changed_at'], name='applicatio_applica_5bd4ac_idx')],
            },
        ),
    ]
