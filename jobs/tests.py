from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.models import Employer, User
from .models import Job


class JobAdvisorTests(TestCase):
    def setUp(self):
        employer_user = User.objects.create_user(
            email='advisor-employer@example.com',
            password='test-password',
            role='employer',
        )
        employer = Employer.objects.create(
            user=employer_user,
            company_name='KGU Tech',
            address='Kiên Giang',
            is_verified=True,
        )
        Job.objects.create(
            employer=employer,
            title='Thực tập sinh Python',
            description='Phát triển API bằng Django.',
            location='Kiên Giang',
            job_type='internship',
            skills_required='Python, Django',
            status='active',
        )

    def test_advisor_recommends_matching_job(self):
        response = self.client.post(
            reverse('job_advisor'),
            {'message': 'Tìm thực tập Python ở Kiên Giang'},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['jobs'][0]['title'], 'Thực tập sinh Python')

    def test_advisor_remembers_criteria_across_messages(self):
        self.client.post(reverse('job_advisor'), {'message': 'Python'})
        response = self.client.post(
            reverse('job_advisor'),
            {'message': 'Chỉ xem thực tập ở Kiên Giang'},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn('Kỹ năng:', payload['context'][0])
        self.assertIn('Địa điểm: Kiên Giang', payload['context'])
        self.assertIn('Hình thức: Thực tập', payload['context'])
        self.assertEqual(payload['jobs'][0]['title'], 'Thực tập sinh Python')

    def test_advisor_reset_clears_context(self):
        self.client.post(reverse('job_advisor'), {'message': 'Python ở Kiên Giang'})
        response = self.client.post(reverse('job_advisor'), {'message': 'Xóa tiêu chí'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['context'], [])


class JobReviewWorkflowTests(TestCase):
    def setUp(self):
        self.employer_user = User.objects.create_user(
            email='employer@example.com',
            password='SecurePass938!',
            role='employer',
        )
        self.employer = Employer.objects.create(
            user=self.employer_user,
            company_name='KGU Tech',
            is_verified=True,
        )
        self.job = Job.objects.create(
            employer=self.employer,
            title='Backend Developer',
            description='Nội dung đã được duyệt.',
            location='Kiên Giang',
            deadline=date.today() + timedelta(days=30),
            status='active',
            reviewed_by=User.objects.create_superuser(
                email='admin@example.com',
                password='SecurePass938!',
            ),
        )
        self.client.force_login(self.employer_user)

    def test_editing_approved_job_returns_it_to_pending_review(self):
        response = self.client.post(reverse('edit_job', args=[self.job.pk]), {
            'title': 'Backend Developer Updated',
            'description': 'Nội dung mới cần được duyệt lại.',
            'requirements': '',
            'benefits': '',
            'location': 'Rạch Giá',
            'job_type': 'fulltime',
            'salary_min': '',
            'salary_max': '',
            'slots': 1,
            'skills_required': 'Python, Django',
            'deadline': (date.today() + timedelta(days=30)).isoformat(),
        })

        self.job.refresh_from_db()
        self.assertRedirects(response, reverse('manage_jobs'))
        self.assertEqual(self.job.status, 'pending')
        self.assertIsNone(self.job.reviewed_by)
        self.assertIsNone(self.job.reviewed_at)
        self.assertEqual(self.job.title, 'Backend Developer Updated')

    def test_close_job_only_accepts_post(self):
        self.assertEqual(
            self.client.get(reverse('delete_job', args=[self.job.pk])).status_code,
            405,
        )

    def test_unverified_employer_cannot_search_candidates(self):
        self.employer.is_verified = False
        self.employer.save(update_fields=['is_verified'])

        response = self.client.get(reverse('search_candidates'))

        self.assertRedirects(response, reverse('manage_jobs'))
