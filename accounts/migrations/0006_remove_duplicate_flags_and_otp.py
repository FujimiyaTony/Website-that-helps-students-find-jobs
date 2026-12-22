"""Dọn dẹp bảng users: bỏ cờ trùng lặp và bảng OTP không dùng.

- User.is_banned  : trùng với "not is_active" -> bỏ (khóa tài khoản = is_active False).
- User.is_verified: trùng với Employer.is_verified -> bỏ.
- EmailOTP        : chưa có chức năng nào dùng -> bỏ bảng.
"""
from django.db import migrations


def lock_banned_users(apps, schema_editor):
    """Trước khi bỏ is_banned: bảo đảm mọi tài khoản bị khóa đều có is_active=False."""
    User = apps.get_model('accounts', 'User')
    User.objects.filter(is_banned=True).update(is_active=False)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_emailotp'),
    ]

    operations = [
        migrations.RunPython(lock_banned_users, migrations.RunPython.noop),
        migrations.RemoveField(model_name='user', name='is_banned'),
        migrations.RemoveField(model_name='user', name='is_verified'),
        migrations.DeleteModel(name='EmailOTP'),
    ]
