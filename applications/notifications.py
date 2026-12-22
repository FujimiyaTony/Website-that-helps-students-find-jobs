import logging
from smtplib import SMTPException

from django.core.mail import BadHeaderError, send_mail
from django.db import transaction
from django.urls import reverse

from .models import JobAlert, Notification

logger = logging.getLogger(__name__)


def _deliver_notification_email(notification_id, subject, body):
    notification = Notification.objects.select_related('recipient').get(pk=notification_id)
    try:
        sent_count = send_mail(
            subject,
            body,
            None,
            [notification.recipient.email],
            fail_silently=False,
        )
    except (BadHeaderError, OSError, SMTPException):
        logger.exception('Could not send notification email %s', notification_id)
        return

    if sent_count == 1:
        Notification.objects.filter(pk=notification_id).update(email_sent=True)
    else:
        logger.error('Notification email %s was not accepted by the email backend', notification_id)


def create_notification(recipient, kind, title, message, target_url, email_subject=None):
    notification = Notification.objects.create(
        recipient=recipient,
        kind=kind,
        title=title,
        message=message,
        target_url=target_url,
    )
    if email_subject:
        transaction.on_commit(
            lambda: _deliver_notification_email(
                notification.pk,
                email_subject,
                f'{message}\n\nXem chi tiết: {target_url}',
            )
        )
    return notification


def notify_application_status_changed(application, status):
    status_label = dict(application.STATUS_CHOICES)[status]
    message = (
        f'Đơn ứng tuyển vị trí "{application.job.title}" đã chuyển sang trạng thái '
        f'"{status_label}".'
    )
    create_notification(
        recipient=application.student.user,
        kind='application_status',
        title='Cập nhật đơn ứng tuyển',
        message=message,
        target_url=reverse('my_applications'),
        email_subject=f'Cập nhật đơn ứng tuyển: {application.job.title}',
    )


def _alert_matches_job(alert, job, searchable_text):
    if alert.keyword and alert.keyword.casefold() not in searchable_text:
        return False
    if alert.location and alert.location.casefold() not in job.location.casefold():
        return False
    if alert.job_type and alert.job_type != job.job_type:
        return False
    return bool(alert.keyword or alert.location or alert.job_type)


def notify_matching_job_alerts(job):
    recipients = {}
    searchable_text = ' '.join([
        job.title,
        job.skills_required,
        job.description,
        job.requirements,
        job.employer.company_name,
        *job.get_skills_list(),
    ]).casefold()
    alerts = JobAlert.objects.select_related('student__user').filter(
        student__user__is_active=True,
    )
    for alert in alerts:
        if not _alert_matches_job(alert, job, searchable_text):
            continue
        entry = recipients.setdefault(alert.student.user_id, {
            'user': alert.student.user,
            'email_enabled': False,
            'alert_names': [],
        })
        entry['email_enabled'] = entry['email_enabled'] or alert.email_enabled
        entry['alert_names'].append(alert.name)

    for entry in recipients.values():
        matched_alerts = ', '.join(entry['alert_names'])
        message = (
            f'Tin tuyển dụng "{job.title}" phù hợp với cảnh báo: {matched_alerts}.'
        )
        create_notification(
            recipient=entry['user'],
            kind='job_match',
            title='Có việc làm mới phù hợp',
            message=message,
            target_url=reverse('job_detail', args=[job.pk]),
            email_subject=(
                f'Việc làm mới phù hợp: {job.title}'
                if entry['email_enabled'] else None
            ),
        )
