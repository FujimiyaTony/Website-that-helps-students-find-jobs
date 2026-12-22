from django.core.management.base import BaseCommand

from accounts.models import Student, sync_skill_tags
from jobs.models import Job


class Command(BaseCommand):
    help = 'Tach ky nang dang luu dang text sang bang Skill va quan he many-to-many.'

    def handle(self, *args, **options):
        student_count = 0
        job_count = 0

        for student in Student.objects.all():
            sync_skill_tags(student, student.skills)
            student_count += 1

        for job in Job.objects.all():
            sync_skill_tags(job, job.skills_required)
            job_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Da dong bo ky nang cho {student_count} sinh vien va {job_count} tin tuyen dung.'
        ))
