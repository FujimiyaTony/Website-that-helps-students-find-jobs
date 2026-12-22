"""Đường dẫn điều hướng (breadcrumb) cho các trang: Trang chủ / Mục / Trang hiện tại."""
from django.urls import reverse

from accounts.models import User


def _job_title(pk):
    from jobs.models import Job
    job = Job.objects.filter(pk=pk).only('title').first()
    return job.title if job else 'Tin tuyển dụng'


def _build(request):
    match = request.resolver_match
    user = request.user
    if match is None:
        return []
    name = match.url_name
    kw = match.kwargs
    role = getattr(user, 'role', None) if user.is_authenticated else None

    home = ('Trang chủ', reverse('home'))
    manage = ('Quản lý tin đăng', reverse('manage_jobs'))
    admin_root = ('Trang quản trị', reverse('admin_dashboard'))

    # ---------- Khu vực admin ----------
    admin_pages = {
        'admin_users': 'Người dùng',
        'admin_jobs': 'Tin tuyển dụng',
        'admin_students': 'Sinh viên',
        'admin_employers': 'Doanh nghiệp',
        'admin_statistics': 'Thống kê',
    }
    if name == 'admin_dashboard':
        return [home, ('Trang quản trị', None)]
    if name in admin_pages:
        return [home, admin_root, (admin_pages[name], None)]
    if name == 'admin_user_detail':
        u = User.objects.filter(pk=kw.get('pk')).first()
        return [home, admin_root, ('Người dùng', reverse('admin_users')),
                (u.display_name if u else 'Chi tiết', None)]
    if name == 'admin_job_detail':
        return [home, admin_root, ('Tin tuyển dụng', reverse('admin_jobs')), (_job_title(kw['pk']), None)]
    if name == 'admin_student_detail':
        from accounts.models import Student
        s = Student.objects.filter(pk=kw.get('pk')).only('full_name').first()
        return [home, admin_root, ('Sinh viên', reverse('admin_students')),
                (s.full_name if s else 'Chi tiết', None)]
    if name == 'admin_employer_detail':
        from accounts.models import Employer
        e = Employer.objects.filter(pk=kw.get('pk')).only('company_name').first()
        return [home, admin_root, ('Doanh nghiệp', reverse('admin_employers')),
                (e.company_name if e else 'Chi tiết', None)]

    # ---------- Việc làm ----------
    if name == 'job_detail':
        return [home, ('Việc làm', reverse('home') + '#jobs'), (_job_title(kw['pk']), None)]
    if name == 'job_advisor':
        return [home, ('Tư vấn việc làm', None)]
    if name == 'post_job':
        return [home, manage, ('Đăng tin mới', None)]
    if name == 'edit_job':
        return [home, manage, ('Chỉnh sửa: ' + _job_title(kw['pk']), None)]
    if name == 'manage_jobs':
        return [home, ('Quản lý tin đăng', None)]
    if name == 'search_candidates':
        return [home, ('Tìm ứng viên', None)]

    # ---------- Ứng tuyển ----------
    if name == 'apply_job':
        return [home, ('Việc làm', reverse('home') + '#jobs'),
                (_job_title(kw['job_pk']), reverse('job_detail', args=[kw['job_pk']])),
                ('Ứng tuyển', None)]
    if name == 'my_applications':
        return [home, ('Đơn ứng tuyển', None)]
    if name == 'saved_jobs':
        return [home, ('Việc đã lưu', None)]
    if name == 'job_applications':
        return [home, manage,
                (_job_title(kw['job_pk']), reverse('job_detail', args=[kw['job_pk']])),
                ('Đơn ứng tuyển', None)]
    if name == 'application_online_cv':
        from applications.models import Application
        app = (Application.objects.select_related('job', 'student')
               .filter(pk=kw.get('pk')).first())
        # chỉ hiện tên khi người xem là chủ tin hoặc admin
        allowed = app and (role == 'admin' or (role == 'employer' and app.job.employer.user_id == user.pk))
        if allowed:
            return [home, manage,
                    (app.job.title, reverse('job_applications', args=[app.job_id])),
                    ('CV trực tuyến: ' + app.student.full_name, None)]
        return [home, manage, ('CV trực tuyến', None)]

    # ---------- Tài khoản / CV ----------
    if name == 'profile':
        return [home, ('Hồ sơ của tôi', None)]
    if name == 'cv_builder':
        return [home, ('CV của tôi', None)]
    if name == 'cv_preview':
        return [home, ('CV của tôi', reverse('cv_builder')), ('Xem trước', None)]

    # ---------- Tin nhắn ----------
    if name == 'inbox':
        return [home, ('Tin nhắn', None)]
    if name == 'conversation_detail':
        from conversations.models import Conversation
        label = 'Cuộc trò chuyện'
        conv = (Conversation.objects.select_related('student', 'employer')
                .filter(pk=kw.get('pk')).first())
        if conv and role == 'student' and conv.student.user_id == user.pk:
            label = conv.employer.company_name
        elif conv and role == 'employer' and conv.employer.user_id == user.pk:
            label = conv.student.full_name
        return [home, ('Tin nhắn', reverse('inbox')), (label, None)]

    return []


def breadcrumbs(request):
    try:
        return {'breadcrumbs': _build(request)}
    except Exception:  # breadcrumb không bao giờ được làm hỏng trang
        return {'breadcrumbs': []}
