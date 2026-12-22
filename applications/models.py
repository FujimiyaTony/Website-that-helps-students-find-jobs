from django.conf import settings
from django.db import models
from accounts.models import Student, User
from jobs.models import Job


class Application(models.Model):
    CV_SOURCE_CHOICES = [
        ('upload', 'CV tải lên khi ứng tuyển'),
        ('profile', 'CV file trong hồ sơ'),
        ('online', 'CV trực tuyến'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Chờ xem xét'),
        ('reviewing', 'Đang xem xét'),
        ('interview', 'Mời phỏng vấn'),
        ('accepted', 'Đã chấp nhận'),
        ('rejected', 'Từ chối'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    cover_letter = models.TextField(blank=True)
    cv_file = models.FileField(upload_to='application_cvs/', blank=True, null=True)
    cv_source = models.CharField(max_length=10, choices=CV_SOURCE_CHOICES, default='upload')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    note = models.TextField(blank=True)

    class Meta:
        db_table = 'applications'
        unique_together = ('student', 'job')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.student.full_name} → {self.job.title}"


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='status_history')
    from_status = models.CharField(max_length=15, choices=Application.STATUS_CHOICES, blank=True)
    to_status = models.CharField(max_length=15, choices=Application.STATUS_CHOICES)
    note = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='application_status_changes',
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'application_status_history'
        ordering = ['-changed_at']
        indexes = [
            models.Index(
                fields=['application', '-changed_at'],
                name='applicatio_applica_5bd4ac_idx',
            ),
        ]

    def __str__(self):
        return f"{self.application_id}: {self.from_status or '-'} -> {self.to_status}"


class SavedJob(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='saved_jobs')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_by')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'saved_jobs'
        unique_together = ('student', 'job')


class JobAlert(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='job_alerts')
    name = models.CharField(max_length=100)
    keyword = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=200, blank=True)
    job_type = models.CharField(max_length=20, choices=Job.JOB_TYPE_CHOICES, blank=True)
    email_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'job_alerts'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.student.full_name}'


class Notification(models.Model):
    KIND_CHOICES = [
        ('job_match', 'Việc làm phù hợp'),
        ('application_status', 'Cập nhật đơn ứng tuyển'),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    kind = models.CharField(max_length=30, choices=KIND_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    target_url = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    email_sent = models.BooleanField(default=False)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['recipient', 'read_at', '-created_at'],
                name='notif_user_read_created_idx',
            ),
        ]

    def __str__(self):
        return f'{self.title} - {self.recipient.email}'
