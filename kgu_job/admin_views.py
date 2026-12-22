from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from datetime import timedelta
from accounts.models import User, Student, Employer
from conversations.models import Conversation
from jobs.models import Job
from applications.models import Application, SavedJob
from applications.notifications import notify_matching_job_alerts

PAGE_SIZE = 15


def _safe_next(request, default):
    """Quay lại đúng trang đang xem sau khi thao tác (chỉ chấp nhận đường dẫn nội bộ)."""
    target = request.POST.get('next') or request.GET.get('next')
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return default


def _paginate(request, queryset):
    page_obj = Paginator(queryset, PAGE_SIZE).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return page_obj, params.urlencode()


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not hasattr(request.user, 'role') or request.user.role != 'admin':
            messages.error(request, 'Bạn không có quyền truy cập trang này.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard_view(request):
    week_start = timezone.now() - timedelta(days=7)
    stats = {
        'total_users': User.objects.count(),
        'students': User.objects.filter(role='student').count(),
        'employers': User.objects.filter(role='employer').count(),
        'admins': User.objects.filter(role='admin').count(),
        'banned': User.objects.filter(is_active=False).count(),
        'active_jobs': Job.objects.filter(status='active').count(),
        'pending_jobs': Job.objects.filter(status='pending').count(),
        'total_companies': Employer.objects.count(),
        'verified_companies': Employer.objects.filter(is_verified=True).count(),
        'total_applications': Application.objects.count(),
        'this_week_applications': Application.objects.filter(applied_at__gte=week_start).count(),
    }
    pending_jobs = Job.objects.filter(status='pending').select_related('employer')[:5]
    recent_users = User.objects.order_by('-created_at')[:5]
    return render(request, 'admin_panel/dashboard.html', {'stats': stats, 'pending_jobs': pending_jobs, 'recent_users': recent_users})


@admin_required
def manage_users_view(request):
    users = User.objects.select_related(
        'student_profile', 'employer_profile', 'admin_profile'
    ).order_by('-created_at')
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')
    search = request.GET.get('q', '').strip()
    if role_filter:
        users = users.filter(role=role_filter)
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'locked':
        users = users.filter(is_active=False)
    if search:
        users = users.filter(
            Q(email__icontains=search)
            | Q(student_profile__full_name__icontains=search)
            | Q(employer_profile__company_name__icontains=search)
        )
    page_obj, query_string = _paginate(request, users)
    return render(request, 'admin_panel/users.html', {
        'page_obj': page_obj, 'users': page_obj.object_list, 'query_string': query_string,
        'role_filter': role_filter, 'status_filter': status_filter, 'search': search,
        'locked_total': User.objects.filter(is_active=False).count(),
    })


@admin_required
def user_detail_view(request, pk):
    account = get_object_or_404(
        User.objects.select_related('student_profile', 'employer_profile', 'admin_profile'), pk=pk
    )
    student = getattr(account, 'student_profile', None)
    employer = getattr(account, 'employer_profile', None)
    ctx = {'account': account, 'student': student, 'employer': employer, 'stats': [], 'recent': []}

    if account.role == 'student' and student:
        by_status = dict(student.applications.values_list('status').annotate(c=Count('id')))
        ctx['stats'] = [
            ('Đơn ứng tuyển', sum(by_status.values()), 'assignment', 'blue'),
            ('Đã được chấp nhận', by_status.get('accepted', 0), 'check_circle', 'green'),
            ('Mời phỏng vấn', by_status.get('interview', 0), 'event_available', 'orange'),
            ('Việc đã lưu', SavedJob.objects.filter(student=student).count(), 'bookmark', 'cyan'),
            ('Cuộc trò chuyện', Conversation.objects.filter(student=student).count(), 'forum', 'purple'),
        ]
        ctx['recent'] = student.applications.select_related('job', 'job__employer').order_by('-applied_at')[:5]
        ctx['completion'], ctx['missing'] = student.profile_completion(
            has_online_cv=hasattr(student, 'cv_profile')
        )
    elif account.role == 'employer' and employer:
        by_status = dict(employer.jobs.values_list('status').annotate(c=Count('id')))
        apps = Application.objects.filter(job__employer=employer)
        ctx['stats'] = [
            ('Tin đã đăng', sum(by_status.values()), 'work', 'blue'),
            ('Đang tuyển', by_status.get('active', 0), 'campaign', 'green'),
            ('Chờ duyệt', by_status.get('pending', 0), 'hourglass_top', 'orange'),
            ('Đơn nhận được', apps.count(), 'inbox', 'cyan'),
            ('Đã tuyển', apps.filter(status='accepted').count(), 'how_to_reg', 'purple'),
        ]
        ctx['recent'] = employer.jobs.annotate(app_count=Count('applications')).order_by('-created_at')[:5]
    elif account.role == 'admin':
        reviewed = account.reviewed_jobs.order_by('-reviewed_at')
        ctx['stats'] = [('Tin đã xử lý', reviewed.count(), 'fact_check', 'blue')]
        ctx['recent'] = reviewed.select_related('employer')[:5]
    return render(request, 'admin_panel/user_detail.html', ctx)


@admin_required
@require_POST
def toggle_ban_user_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, 'Bạn không thể tự khóa tài khoản quản trị đang sử dụng.')
        return redirect(_safe_next(request, 'admin_users'))

    user.is_active = not user.is_active
    user.save(update_fields=['is_active', 'updated_at'])
    action = 'Mở khóa' if user.is_active else 'Khóa'
    messages.success(request, f'{action} tài khoản {user.email} thành công!')
    return redirect(_safe_next(request, 'admin_users'))


@admin_required
def manage_jobs_admin_view(request):
    jobs = Job.objects.select_related('employer').annotate(
        app_count=Count('applications', distinct=True),
        accepted_count=Count('applications', filter=Q(applications__status='accepted'), distinct=True),
    ).order_by('-created_at')
    status_filter = request.GET.get('status', '')
    search = request.GET.get('q', '').strip()
    if status_filter:
        jobs = jobs.filter(status=status_filter)
    if search:
        jobs = jobs.filter(Q(title__icontains=search) | Q(employer__company_name__icontains=search))
    page_obj, query_string = _paginate(request, jobs)
    counts = dict(Job.objects.values_list('status').annotate(c=Count('id')))
    return render(request, 'admin_panel/jobs.html', {
        'page_obj': page_obj, 'jobs': page_obj.object_list, 'query_string': query_string,
        'status_filter': status_filter, 'search': search,
        'status_tabs': [(value, label, counts.get(value, 0)) for value, label in Job.STATUS_CHOICES],
        'total_jobs': sum(counts.values()),
    })


@admin_required
def job_detail_admin_view(request, pk):
    job = get_object_or_404(Job.objects.select_related('employer', 'employer__user', 'reviewed_by'), pk=pk)
    applications = job.applications.select_related('student', 'student__user').order_by('-applied_at')
    counts = dict(job.applications.values_list('status').annotate(c=Count('id')))
    return render(request, 'admin_panel/job_detail.html', {
        'job': job,
        'applications': applications,
        'status_summary': [(value, label, counts.get(value, 0)) for value, label in Application.STATUS_CHOICES],
        'total_applications': sum(counts.values()),
        'saved_count': job.saved_by.count(),
    })


@admin_required
@require_POST
def change_job_status_view(request, pk):
    """Admin đóng / mở lại một tin đang hoạt động."""
    job = get_object_or_404(Job, pk=pk)
    action = request.POST.get('action')
    target = _safe_next(request, None) or None
    if action == 'close' and job.status in {'active', 'paused'}:
        job.status = 'closed'
        job.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Đã đóng tin "{job.title}".')
    elif action == 'reopen' and job.status in {'closed', 'paused'}:
        job.status = 'active'
        job.save(update_fields=['status', 'updated_at'])
        notify_matching_job_alerts(job)
        messages.success(request, f'Đã mở lại tin "{job.title}".')
    else:
        messages.error(request, 'Không thể thực hiện thao tác này với trạng thái hiện tại của tin.')
    return redirect(target) if target else redirect('admin_job_detail', pk=job.pk)


@admin_required
@require_POST
def approve_job_view(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.status != 'pending':
        messages.error(request, 'Chỉ có thể duyệt hoặc từ chối tin đang chờ duyệt.')
        return redirect(_safe_next(request, 'admin_jobs'))

    action = request.POST.get('action')
    if action == 'approve':
        job.status = 'active'
        job.rejection_reason = ''
        job.reviewed_by = request.user
        job.reviewed_at = timezone.now()
        job.save(update_fields=['status', 'rejection_reason', 'reviewed_by', 'reviewed_at'])
        notify_matching_job_alerts(job)
        messages.success(request, f'Đã duyệt tin tuyển dụng "{job.title}".')
    elif action == 'reject':
        reason = request.POST.get('rejection_reason', '').strip()
        if not reason:
            messages.error(request, 'Vui lòng nhập lý do từ chối tin tuyển dụng.')
            return redirect(_safe_next(request, 'admin_jobs'))
        job.status = 'rejected'
        job.rejection_reason = reason
        job.reviewed_by = request.user
        job.reviewed_at = timezone.now()
        job.save(update_fields=['status', 'rejection_reason', 'reviewed_by', 'reviewed_at'])
        messages.warning(request, f'Đã từ chối tin tuyển dụng "{job.title}".')
    else:
        messages.error(request, 'Hành động duyệt tin không hợp lệ.')
    return redirect(_safe_next(request, 'admin_jobs'))


@admin_required
def manage_students_view(request):
    students = Student.objects.select_related('user').annotate(
        app_count=Count('applications', distinct=True)
    ).order_by('-user__created_at')
    search = request.GET.get('q', '')
    major = request.GET.get('major', '')
    if search:
        students = students.filter(Q(full_name__icontains=search) | Q(user__email__icontains=search))
    if major:
        students = students.filter(major__icontains=major)
    majors = Student.objects.values_list('major', flat=True).distinct().exclude(major='')
    page_obj, query_string = _paginate(request, students)
    return render(request, 'admin_panel/students.html', {
        'students': page_obj.object_list, 'page_obj': page_obj, 'query_string': query_string,
        'search': search, 'major': major, 'majors': majors,
    })


@admin_required
def student_detail_view(request, pk):
    student = get_object_or_404(Student, pk=pk)
    applications = student.applications.select_related('job', 'job__employer').order_by('-applied_at')
    return render(request, 'admin_panel/student_detail.html', {
        'student': student, 'applications': applications
    })


@admin_required
def manage_employers_view(request):
    employers = Employer.objects.select_related('user').annotate(
        job_count=Count('jobs', distinct=True),
        app_count=Count('jobs__applications', distinct=True)
    ).order_by('-user__created_at')
    search = request.GET.get('q', '')
    verified = request.GET.get('verified', '')
    if search:
        employers = employers.filter(Q(company_name__icontains=search) | Q(user__email__icontains=search))
    if verified == '1':
        employers = employers.filter(is_verified=True)
    elif verified == '0':
        employers = employers.filter(is_verified=False)
    page_obj, query_string = _paginate(request, employers)
    return render(request, 'admin_panel/employers.html', {
        'employers': page_obj.object_list, 'page_obj': page_obj, 'query_string': query_string,
        'search': search, 'verified': verified,
    })


@admin_required
def employer_detail_view(request, pk):
    employer = get_object_or_404(Employer, pk=pk)
    jobs = employer.jobs.annotate(app_count=Count('applications')).order_by('-created_at')
    return render(request, 'admin_panel/employer_detail.html', {
        'employer': employer, 'jobs': jobs
    })


@admin_required
@require_POST
def toggle_verify_employer_view(request, pk):
    employer = get_object_or_404(Employer, pk=pk)
    with transaction.atomic():
        employer.is_verified = not employer.is_verified
        employer.save(update_fields=['is_verified'])
    action = 'Xác minh' if employer.is_verified else 'Hủy xác minh'
    messages.success(request, f'{action} doanh nghiệp {employer.company_name} thành công!')
    return redirect(_safe_next(request, 'admin_employers'))


@admin_required
def statistics_view(request):
    now = timezone.now()
    try:
        days = int(request.GET.get('days', 30))
    except (TypeError, ValueError):
        days = 30
    days = max(1, min(days, 365))
    start_date = now - timedelta(days=days)
    
    stats = {
        'new_users': User.objects.filter(created_at__gte=start_date).count(),
        'new_jobs': Job.objects.filter(created_at__gte=start_date).count(),
        'new_applications': Application.objects.filter(applied_at__gte=start_date).count(),
        'active_jobs': Job.objects.filter(status='active').count(),
        'total_users': User.objects.count(),
        'total_applications': Application.objects.count(),
    }
    
    # Jobs by type
    jobs_by_type = Job.objects.values('job_type').annotate(count=Count('id'))
    
    # Top employers
    top_employers = Employer.objects.annotate(job_count=Count('jobs')).order_by('-job_count')[:5]
    
    return render(request, 'admin_panel/statistics.html', {
        'stats': stats, 'days': days,
        'jobs_by_type': jobs_by_type,
        'top_employers': top_employers,
    })
