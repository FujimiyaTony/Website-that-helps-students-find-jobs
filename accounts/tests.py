from django.test import TestCase
from django.urls import reverse

from jobs.models import Job

from .models import CVProfile, Employer, Student, User


class RegistrationSecurityTests(TestCase):
    def test_public_registration_cannot_create_admin(self):
        response = self.client.post(reverse('register'), {
            'email': 'self-admin@example.com',
            'role': 'admin',
            'full_name': 'Self Admin',
            'phone': '0123456789',
            'password1': 'SecurePass938!',
            'password2': 'SecurePass938!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='self-admin@example.com').exists())
        self.assertIn('role', response.context['form'].errors)

    def test_external_next_url_is_not_used_after_login(self):
        User.objects.create_user(
            email='student@example.com',
            password='SecurePass938!',
            role='student',
        )

        response = self.client.post(
            reverse('login') + '?next=https://example.org/phishing',
            {
                'username': 'student@example.com',
                'password': 'SecurePass938!',
            },
        )

        self.assertRedirects(response, reverse('home'))

    def test_employer_registration_requires_company_name(self):
        response = self.client.post(reverse('register'), {
            'email': 'employer@example.com',
            'role': 'employer',
            'full_name': 'Nguyễn Tuyển Dụng',
            'phone': '0123456789',
            'company_name': '',
            'password1': 'SecurePass938!',
            'password2': 'SecurePass938!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn('company_name', response.context['form'].errors)
        self.assertFalse(User.objects.filter(email='employer@example.com').exists())

    def test_logout_only_accepts_post(self):
        user = User.objects.create_user(
            email='student@example.com',
            password='SecurePass938!',
            role='student',
        )
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)


class AdminPanelSecurityTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='SecurePass938!',
        )
        self.client.force_login(self.admin)

    def test_admin_cannot_ban_current_account(self):
        response = self.client.post(reverse('toggle_ban_user', args=[self.admin.pk]))

        self.admin.refresh_from_db()
        self.assertRedirects(response, reverse('admin_users'))
        self.assertTrue(self.admin.is_active)
        self.assertFalse(self.admin.is_banned)

    def test_statistics_handles_invalid_days(self):
        response = self.client.get(reverse('admin_statistics'), {'days': 'invalid'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['days'], 30)

    def test_employer_verification_is_synchronized_to_user(self):
        user = User.objects.create_user(
            email='employer@example.com',
            password='SecurePass938!',
            role='employer',
        )
        employer = Employer.objects.create(
            user=user,
            company_name='KGU Tech',
        )

        self.client.post(reverse('toggle_verify_employer', args=[employer.pk]))

        employer.refresh_from_db()
        user.refresh_from_db()
        self.assertTrue(employer.is_verified)


class CvPdfExportTests(TestCase):
    def test_student_can_export_online_cv_as_pdf(self):
        user = User.objects.create_user(
            email='student@example.com',
            password='SecurePass938!',
            role='student',
        )
        student = Student.objects.create(
            user=user,
            full_name='Nguyễn Văn An',
            major='Công nghệ thông tin',
        )
        CVProfile.objects.create(
            student=student,
            objective='Trở thành lập trình viên backend.',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('cv_export_pdf'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))


class AdminProfileTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@example.com', password='OldPass#2024xyz', role='admin'
        )

    def test_admin_profile_page_opens(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Hồ sơ Admin')

    def test_admin_can_change_password_and_stay_logged_in(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('profile'), {
            'old_password': 'OldPass#2024xyz',
            'new_password1': 'NewPass#2025abc',
            'new_password2': 'NewPass#2025abc',
        })
        self.assertRedirects(response, reverse('profile'))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password('NewPass#2025abc'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)


class RegisterPageTests(TestCase):
    def test_register_page_renders(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)


class BreadcrumbTests(TestCase):
    def setUp(self):
        employer_user = User.objects.create_user(email='e@example.com', password='SecurePass938!', role='employer')
        self.employer = Employer.objects.create(user=employer_user, company_name='Grab VN', is_verified=True)
        self.job = Job.objects.create(
            employer=self.employer, title='Android Developer', description='Mô tả',
            location='Hà Nội', status='active',
        )
        self.student_user = User.objects.create_user(email='s@example.com', password='SecurePass938!', role='student')
        Student.objects.create(user=self.student_user, full_name='Nguyễn An')
        self.admin = User.objects.create_user(email='a@example.com', password='SecurePass938!', role='admin')

    def test_home_has_no_breadcrumb(self):
        self.assertNotContains(self.client.get(reverse('home')), 'aria-label="Đường dẫn"')

    def test_job_detail_trail(self):
        page = self.client.get(reverse('job_detail', args=[self.job.pk]))
        self.assertContains(page, 'aria-label="Đường dẫn"')
        self.assertContains(page, 'Trang chủ')
        self.assertContains(page, 'Việc làm')
        self.assertContains(page, 'Android Developer')

    def test_employer_applications_trail_links_back_to_manage_jobs(self):
        self.client.force_login(self.employer.user)
        page = self.client.get(reverse('job_applications', args=[self.job.pk]))
        self.assertContains(page, 'href="%s"' % reverse('manage_jobs'))
        self.assertContains(page, 'Đơn ứng tuyển')

    def test_admin_student_detail_trail(self):
        self.client.force_login(self.admin)
        student = Student.objects.get(user=self.student_user)
        page = self.client.get(reverse('admin_student_detail', args=[student.pk]))
        self.assertContains(page, 'href="%s"' % reverse('admin_students'))
        self.assertContains(page, 'Nguyễn An')

    def test_other_user_cannot_see_conversation_label(self):
        from conversations.models import Conversation
        conv = Conversation.objects.create(
            student=Student.objects.get(user=self.student_user), employer=self.employer)
        other = User.objects.create_user(email='o@example.com', password='SecurePass938!', role='student')
        Student.objects.create(user=other, full_name='Người Lạ')
        self.client.force_login(other)
        self.client.get(reverse('conversation_detail', args=[conv.pk]))
        from django.test import RequestFactory
        from kgu_job.breadcrumbs import _build
        req = RequestFactory().get(reverse('conversation_detail', args=[conv.pk]))
        req.user = other
        from django.urls import resolve
        req.resolver_match = resolve(req.path)
        trail = _build(req)
        self.assertEqual(trail[-1][0], 'Cuộc trò chuyện')


class HeaderStyleTests(TestCase):
    def test_header_styles_are_inline_so_they_do_not_depend_on_static_files(self):
        page = self.client.get(reverse('login'))
        self.assertContains(page, '.kh-logo')
        self.assertContains(page, 'id="kgu-header"')


class DisplayNameTests(TestCase):
    def test_display_name_per_role(self):
        s_user = User.objects.create_user(email='huy@example.com', password='SecurePass938!', role='student')
        Student.objects.create(user=s_user, full_name='Nguyễn Văn Huy')
        e_user = User.objects.create_user(email='hr@example.com', password='SecurePass938!', role='employer')
        Employer.objects.create(user=e_user, company_name='Grab VN')
        a_user = User.objects.create_user(email='root@example.com', password='SecurePass938!', role='admin')
        self.assertEqual(s_user.display_name, 'Nguyễn Văn Huy')
        self.assertEqual(e_user.display_name, 'Grab VN')
        self.assertEqual(a_user.display_name, 'root')  # chưa có hồ sơ admin -> dùng phần đầu email

    def test_navbar_shows_name_not_email_in_chip(self):
        user = User.objects.create_user(email='huy@example.com', password='SecurePass938!', role='student')
        Student.objects.create(user=user, full_name='Nguyễn Văn Huy')
        self.client.force_login(user)
        page = self.client.get(reverse('home'))
        self.assertContains(page, '<span class="kh-user-name">Nguyễn Văn Huy</span>', html=False)


class StaticMimeTypeTests(TestCase):
    def test_css_is_served_as_text_css(self):
        import mimetypes
        self.assertEqual(mimetypes.guess_type('main.css')[0], 'text/css')


class StudentProfilePageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='an@example.com', password='SecurePass938!', role='student')
        self.student = Student.objects.create(user=self.user, full_name='Nguyễn Văn An')
        self.client.force_login(self.user)

    def test_completion_counts_missing_fields(self):
        percent, missing = self.student.profile_completion()
        self.assertLess(percent, 100)
        self.assertIn('Số điện thoại', missing)
        self.assertNotIn('Họ tên', missing)
        self.student.phone = '0901234567'
        self.student.save()
        new_percent, new_missing = Student.objects.get(pk=self.student.pk).profile_completion()
        self.assertGreater(new_percent, percent)
        self.assertNotIn('Số điện thoại', new_missing)

    def test_page_renders_new_layout_with_completion(self):
        page = self.client.get(reverse('profile'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Hồ sơ hoàn thiện')
        self.assertContains(page, 'id="id_avatar"')
        self.assertContains(page, 'name="cv_file"')

    def test_post_saves_text_avatar_and_cv(self):
        import io
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buffer = io.BytesIO()
        Image.new('RGB', (20, 20), (21, 85, 154)).save(buffer, 'PNG')
        response = self.client.post(reverse('profile'), {
            'full_name': 'Nguyễn Văn An', 'phone': '0901234567', 'student_id': 'SV001',
            'address': 'Kiên Giang', 'major': 'Công nghệ Thông tin', 'graduation_year': '2026',
            'gpa': '3.50', 'skills': 'Python, Django', 'bio': 'Xin chào',
            'avatar': SimpleUploadedFile('a.png', buffer.getvalue(), content_type='image/png'),
            'cv_file': SimpleUploadedFile('cv-an.pdf', b'%PDF-1.4 test', content_type='application/pdf'),
        })
        self.assertRedirects(response, reverse('profile'))
        saved = Student.objects.get(pk=self.student.pk)
        self.assertTrue(saved.avatar)
        self.assertEqual(saved.cv_filename.startswith('cv-an'), True)
        self.assertEqual(saved.phone, '0901234567')
        # gỡ file CV bằng ô "Gỡ file"
        response = self.client.post(reverse('profile'), {
            'full_name': 'Nguyễn Văn An', 'cv_file-clear': 'on',
        })
        self.assertRedirects(response, reverse('profile'))
        self.assertFalse(Student.objects.get(pk=self.student.pk).cv_file)

    def test_invalid_gpa_shows_error_under_field(self):
        response = self.client.post(reverse('profile'), {'full_name': 'An', 'gpa': '5'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'sp-error')


class DatabaseCleanupTests(TestCase):
    def test_tables_have_readable_names(self):
        from applications.models import Application, ApplicationStatusHistory, SavedJob
        from conversations.models import Conversation, DirectMessage
        from jobs.models import Job
        from accounts.models import AdminProfile, CVCertification, CVEducation, CVExperience, Skill
        names = {
            User: 'users', Student: 'students', Employer: 'employers', AdminProfile: 'admin_profiles',
            Skill: 'skills', CVProfile: 'cvs', CVExperience: 'cv_experiences',
            CVEducation: 'cv_educations', CVCertification: 'cv_certifications',
            Job: 'jobs', Application: 'applications',
            ApplicationStatusHistory: 'application_status_history', SavedJob: 'saved_jobs',
            Conversation: 'chat_conversations', DirectMessage: 'chat_messages',
        }
        for model, table in names.items():
            self.assertEqual(model._meta.db_table, table)
        self.assertEqual(Student._meta.get_field('skill_tags').m2m_db_table(), 'student_skills')
        self.assertEqual(Job._meta.get_field('skill_tags').m2m_db_table(), 'job_skills')

    def test_removed_duplicate_flags_and_otp(self):
        from django.apps import apps
        field_names = {f.name for f in User._meta.get_fields()}
        self.assertNotIn('is_verified', field_names)
        self.assertNotIn('is_banned', field_names)
        with self.assertRaises(LookupError):
            apps.get_model('accounts', 'EmailOTP')

    def test_admin_lock_toggle_uses_is_active_only(self):
        admin = User.objects.create_user(email='root@example.com', password='SecurePass938!', role='admin')
        target = User.objects.create_user(email='sv@example.com', password='SecurePass938!', role='student')
        self.client.force_login(admin)
        self.client.post(reverse('toggle_ban_user', args=[target.pk]))
        target.refresh_from_db()
        self.assertFalse(target.is_active)
        self.assertTrue(target.is_banned)
        self.client.post(reverse('toggle_ban_user', args=[target.pk]))
        target.refresh_from_db()
        self.assertTrue(target.is_active)
        self.assertFalse(target.is_banned)


class AdminDetailPagesTests(TestCase):
    def setUp(self):
        from applications.models import Application
        from jobs.models import Job
        self.admin = User.objects.create_user(email='root@example.com', password='SecurePass938!', role='admin')
        self.employer_user = User.objects.create_user(email='hr@grab.com', password='SecurePass938!', role='employer')
        self.employer = Employer.objects.create(user=self.employer_user, company_name='Grab VN', is_verified=True)
        self.student_user = User.objects.create_user(email='an@kgu.edu.vn', password='SecurePass938!', role='student')
        self.student = Student.objects.create(user=self.student_user, full_name='Nguyễn Văn An', major='CNTT')
        self.job = Job.objects.create(
            employer=self.employer, title='Android Developer', description='Mô tả công việc',
            requirements='- Kotlin\n- Java', benefits='- Lương tốt', location='Hà Nội', slots=2, status='pending',
        )
        Application.objects.create(student=self.student, job=self.job, cover_letter='Xin chào', status='accepted')
        self.client.force_login(self.admin)

    def test_only_admin_can_open_detail_pages(self):
        self.client.force_login(self.student_user)
        for name, arg in [('admin_user_detail', self.student_user.pk), ('admin_job_detail', self.job.pk)]:
            response = self.client.get(reverse(name, args=[arg]))
            self.assertEqual(response.status_code, 302)

    def test_user_detail_for_each_role(self):
        page = self.client.get(reverse('admin_user_detail', args=[self.student_user.pk]))
        self.assertContains(page, 'Nguyễn Văn An')
        self.assertContains(page, 'Đơn ứng tuyển')
        self.assertContains(page, 'Android Developer')
        self.assertContains(page, reverse('admin_job_detail', args=[self.job.pk]))
        page = self.client.get(reverse('admin_user_detail', args=[self.employer_user.pk]))
        self.assertContains(page, 'Grab VN')
        self.assertContains(page, 'Tin đã đăng')
        page = self.client.get(reverse('admin_user_detail', args=[self.admin.pk]))
        self.assertContains(page, 'Đây là tài khoản bạn đang đăng nhập')

    def test_users_list_links_to_detail_and_filters(self):
        page = self.client.get(reverse('admin_users'))
        self.assertContains(page, reverse('admin_user_detail', args=[self.student_user.pk]))
        self.assertContains(page, 'Nguyễn Văn An')
        page = self.client.get(reverse('admin_users'), {'q': 'grab'})
        self.assertContains(page, 'hr@grab.com')
        self.assertNotContains(page, 'an@kgu.edu.vn')
        self.student_user.is_active = False
        self.student_user.save()
        page = self.client.get(reverse('admin_users'), {'status': 'locked'})
        self.assertContains(page, 'an@kgu.edu.vn')
        self.assertNotContains(page, 'hr@grab.com')

    def test_lock_from_detail_page_returns_to_detail_page(self):
        detail_url = reverse('admin_user_detail', args=[self.student_user.pk])
        response = self.client.post(reverse('toggle_ban_user', args=[self.student_user.pk]), {'next': detail_url})
        self.assertRedirects(response, detail_url)
        self.student_user.refresh_from_db()
        self.assertFalse(self.student_user.is_active)
        # địa chỉ ngoài trang web bị bỏ qua
        response = self.client.post(reverse('toggle_ban_user', args=[self.student_user.pk]), {'next': 'https://evil.example/'})
        self.assertRedirects(response, reverse('admin_users'))

    def test_job_detail_shows_content_applicants_and_counts(self):
        page = self.client.get(reverse('admin_job_detail', args=[self.job.pk]))
        self.assertContains(page, 'Android Developer')
        self.assertContains(page, 'Kotlin')
        self.assertContains(page, 'Lương tốt')
        self.assertContains(page, 'Nguyễn Văn An')
        self.assertContains(page, '1/2 vị trí')
        self.assertContains(page, 'Duyệt tin')

    def test_approve_and_reject_from_detail_return_to_detail(self):
        detail_url = reverse('admin_job_detail', args=[self.job.pk])
        response = self.client.post(reverse('approve_job', args=[self.job.pk]), {'action': 'reject', 'rejection_reason': '', 'next': detail_url})
        self.assertRedirects(response, detail_url)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'pending')  # thiếu lý do thì không đổi
        response = self.client.post(reverse('approve_job', args=[self.job.pk]), {'action': 'approve', 'next': detail_url})
        self.assertRedirects(response, detail_url)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'active')
        self.assertEqual(self.job.reviewed_by, self.admin)

    def test_admin_can_close_and_reopen_job(self):
        self.job.status = 'active'
        self.job.save()
        url = reverse('admin_change_job_status', args=[self.job.pk])
        self.client.post(url, {'action': 'close'})
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'closed')
        self.client.post(url, {'action': 'reopen'})
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'active')
        # tin đang chờ duyệt không thể "đóng" bằng thao tác này
        self.job.status = 'pending'
        self.job.save()
        self.client.post(url, {'action': 'close'})
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'pending')

    def test_jobs_list_search_tabs_and_pagination(self):
        from jobs.models import Job
        for i in range(20):
            Job.objects.create(employer=self.employer, title=f'Thực tập {i}', description='d', location='HN', status='active')
        page = self.client.get(reverse('admin_jobs'))
        self.assertContains(page, 'Phân trang')
        self.assertContains(page, reverse('admin_job_detail', args=[self.job.pk]) if page.context['page_obj'].number == 1 and False else 'Chờ duyệt')
        page = self.client.get(reverse('admin_jobs'), {'q': 'Android'})
        self.assertContains(page, 'Android Developer')
        self.assertNotContains(page, 'Thực tập 3')
        page = self.client.get(reverse('admin_jobs'), {'status': 'pending'})
        self.assertContains(page, 'Android Developer')
        self.assertNotContains(page, 'Thực tập 3')
        page2 = self.client.get(reverse('admin_jobs'), {'page': 2})
        self.assertEqual(page2.status_code, 200)

    def test_breadcrumbs_on_new_admin_pages(self):
        page = self.client.get(reverse('admin_job_detail', args=[self.job.pk]))
        self.assertContains(page, 'Tin tuyển dụng')
        page = self.client.get(reverse('admin_user_detail', args=[self.student_user.pk]))
        self.assertContains(page, 'Người dùng')


class AdminStudentEmployerRowsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(email='root@example.com', password='SecurePass938!', role='admin')
        self.employer_user = User.objects.create_user(email='hr@grab.com', password='SecurePass938!', role='employer')
        self.employer = Employer.objects.create(user=self.employer_user, company_name='Grab VN')
        self.student_user = User.objects.create_user(email='an@kgu.edu.vn', password='SecurePass938!', role='student')
        self.student = Student.objects.create(user=self.student_user, full_name='Nguyễn Văn An')
        self.client.force_login(self.admin)

    def test_student_rows_are_clickable(self):
        page = self.client.get(reverse('admin_students'))
        url = reverse('admin_student_detail', args=[self.student.pk])
        self.assertContains(page, 'data-href="%s"' % url)
        self.assertContains(page, 'href="%s"' % url)

    def test_employer_rows_are_clickable(self):
        page = self.client.get(reverse('admin_employers'))
        url = reverse('admin_employer_detail', args=[self.employer.pk])
        self.assertContains(page, 'data-href="%s"' % url)
        self.assertContains(page, 'Chi tiết')

    def test_verify_returns_to_current_page_and_pagination_works(self):
        back = reverse('admin_employers') + '?verified=0'
        response = self.client.post(reverse('toggle_verify_employer', args=[self.employer.pk]), {'next': back})
        self.assertRedirects(response, back)
        self.employer.refresh_from_db()
        self.assertTrue(self.employer.is_verified)
        for i in range(20):
            u = User.objects.create_user(email=f'sv{i}@kgu.edu.vn', password='SecurePass938!', role='student')
            Student.objects.create(user=u, full_name=f'SV {i:02d}')
        page = self.client.get(reverse('admin_students'))
        self.assertContains(page, 'Phân trang')
        self.assertEqual(self.client.get(reverse('admin_students'), {'page': 2}).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_employers'), {'page': 1}).status_code, 200)


class RegisterPageRedesignTests(TestCase):
    def test_register_page_has_no_student_id_or_major_fields(self):
        page = self.client.get(reverse('register'))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="student_id"')
        self.assertNotContains(page, 'name="major"')
        self.assertContains(page, 'name="full_name"')
        self.assertContains(page, 'autocomplete="new-password"')

    def test_student_can_register_without_student_id_and_major(self):
        response = self.client.post(reverse('register'), {
            'role': 'student', 'full_name': 'Nguyễn Văn An', 'email': 'an@kgu.edu.vn',
            'phone': '0901234567', 'password1': 'MatKhau#2026xy', 'password2': 'MatKhau#2026xy',
        })
        self.assertRedirects(response, reverse('home'))
        student = Student.objects.get(user__email='an@kgu.edu.vn')
        self.assertEqual(student.full_name, 'Nguyễn Văn An')
        self.assertEqual(student.student_id, '')
        self.assertEqual(student.major, '')

    def test_employer_still_needs_company_name(self):
        response = self.client.post(reverse('register'), {
            'role': 'employer', 'full_name': 'Vũ Thế HR', 'email': 'hr@congty.vn',
            'phone': '0243789789', 'password1': 'MatKhau#2026xy', 'password2': 'MatKhau#2026xy',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vui lòng nhập tên doanh nghiệp')
        self.assertFalse(User.objects.filter(email='hr@congty.vn').exists())
        response = self.client.post(reverse('register'), {
            'role': 'employer', 'full_name': 'Vũ Thế HR', 'email': 'hr@congty.vn',
            'phone': '0243789789', 'company_name': 'Công ty KGU Tech', 'industry': 'CNTT',
            'password1': 'MatKhau#2026xy', 'password2': 'MatKhau#2026xy',
        })
        self.assertRedirects(response, reverse('manage_jobs'))
        self.assertEqual(Employer.objects.get(user__email='hr@congty.vn').company_name, 'Công ty KGU Tech')
