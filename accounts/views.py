from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse
from django.template.loader import get_template
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify
from django.views.decorators.http import require_POST
import logging
import random
import secrets
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .forms import (
    LoginForm, RegisterForm, StudentProfileForm, EmployerProfileForm,
    CVProfileForm, CVExperienceForm, CVEducationForm, CVCertificationForm,
)
from .models import User, Student, Employer, CVProfile, CVExperience, CVEducation, CVCertification

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Lấy địa chỉ IP thực tế của client từ request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    return ip or '127.0.0.1'


def is_internal_network_ip(ip_str):
    """
    Kiểm tra xem IP có thuộc mạng nội bộ của trường KGU hoặc IP được cấp phép hay không.
    Nhằm kiểm soát chặt chẽ tính xác thực của tin tuyển dụng từ Doanh nghiệp.
    """
    if not ip_str:
        return False, "Không xác định được địa chỉ IP"
    if ip_str in ('127.0.0.1', '::1', 'localhost'):
        return True, "Mạng cục bộ (Localhost)"
    try:
        ip_obj = ipaddress.ip_address(ip_str)
        if ip_obj.is_private or ip_obj.is_loopback:
            return True, f"Mạng nội bộ trường ({ip_str})"

        allowed_ips = getattr(settings, 'KGU_ALLOWED_EMPLOYER_IPS', [])
        for allowed in allowed_ips:
            if ip_obj in ipaddress.ip_network(allowed, strict=False):
                return True, f"Mạng được cấp phép ({ip_str})"
    except ValueError:
        return False, f"Địa chỉ IP không hợp lệ ({ip_str})"

    return False, f"Ngoài mạng nội bộ ({ip_str})"


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.GET.get('next') or request.POST.get('next', '')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_banned:
                messages.error(request, 'Tài khoản của bạn đã bị khóa. Vui lòng liên hệ ban quản trị.')
                return render(request, 'accounts/login.html', {'form': form, 'next': next_url})

            remember_me = request.POST.get('remember_me')
            if remember_me:
                request.session.set_expiry(1209600)  # 2 tuần
            else:
                request.session.set_expiry(0)  # Đóng trình duyệt là hết hạn

            login(request, user)
            messages.success(request, f'Chào mừng bạn trở lại!')

            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            if user.role == 'admin':
                return redirect('admin_dashboard')
            elif user.role == 'employer':
                return redirect('manage_jobs')
            return redirect('home')
        else:
            messages.error(request, 'Email hoặc mật khẩu không chính xác!')
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {
        'form': form,
        'next': next_url,
    })


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                role = user.role
                full_name = form.cleaned_data.get('full_name', '')
                phone = form.cleaned_data.get('phone', '')

                if role == 'student':
                    Student.objects.create(
                        user=user,
                        full_name=full_name,
                        phone=phone,
                    )
                else:
                    Employer.objects.create(
                        user=user,
                        company_name=form.cleaned_data['company_name'],
                        industry=form.cleaned_data.get('industry', ''),
                        address=form.cleaned_data.get('address', ''),
                        contact_person=full_name,
                        phone=phone,
                    )
            
            login(request, user)
            messages.success(request, 'Tạo tài khoản thành công! Chào mừng bạn đến với WEBSITE TÌM KIẾM VIỆC LÀM SINH VIÊN KGU.')
            if role == 'employer':
                return redirect('manage_jobs')
            return redirect('home')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    else:
        form = RegisterForm()
    
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    user = request.user
    if user.role == 'student':
        profile, _ = Student.objects.get_or_create(user=user, defaults={'full_name': user.email.split('@')[0]})
        if request.method == 'POST':
            form = StudentProfileForm(request.POST, request.FILES, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(request, 'Cập nhật hồ sơ thành công!')
                return redirect('profile')
        else:
            form = StudentProfileForm(instance=profile)
        # Kiểm tra xem đã tạo CV trực tuyến chưa
        has_cv = CVProfile.objects.filter(student=profile).exists()
        for field in form.fields.values():
            field.widget.attrs['class'] = 'sp-input'
        completion, missing = profile.profile_completion(has_online_cv=has_cv)
        return render(request, 'accounts/student_profile.html', {
            'form': form, 'profile': profile, 'has_cv': has_cv,
            'completion': completion, 'missing_fields': missing,
        })
    
    elif user.role == 'employer':
        profile, _ = Employer.objects.get_or_create(user=user, defaults={'company_name': user.email.split('@')[0]})
        if request.method == 'POST':
            form = EmployerProfileForm(request.POST, request.FILES, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(request, 'Cập nhật thông tin công ty thành công!')
                return redirect('profile')
        else:
            form = EmployerProfileForm(instance=profile)
        return render(request, 'accounts/employer_profile.html', {'form': form, 'profile': profile})

    elif user.role == 'admin':
        if request.method == 'POST':
            form = PasswordChangeForm(user, request.POST)
            if form.is_valid():
                form.save()
                update_session_auth_hash(request, form.user)  # giữ đăng nhập sau khi đổi mật khẩu
                messages.success(request, 'Đổi mật khẩu thành công!')
                return redirect('profile')
        else:
            form = PasswordChangeForm(user)
        for field in form.fields.values():
            field.widget.attrs['class'] = 'input-modern'
        return render(request, 'accounts/admin_profile.html', {'form': form})

    return redirect('home')


# ===== CV BUILDER VIEWS =====

@login_required
def cv_builder_view(request):
    """Trang xây dựng CV trực tuyến"""
    if request.user.role != 'student':
        messages.error(request, 'Chỉ sinh viên mới có thể tạo CV trực tuyến.')
        return redirect('home')

    student = get_object_or_404(Student, user=request.user)
    cv, _ = CVProfile.objects.get_or_create(student=student)

    # Xử lý xóa các entries
    if request.method == 'POST':
        action = request.POST.get('action', '')

        # Xóa kinh nghiệm
        if action.startswith('delete_exp_'):
            exp_id = action.replace('delete_exp_', '')
            CVExperience.objects.filter(pk=exp_id, cv=cv).delete()
            messages.success(request, 'Đã xóa kinh nghiệm.')
            return redirect('cv_builder')

        # Xóa học vấn
        if action.startswith('delete_edu_'):
            edu_id = action.replace('delete_edu_', '')
            CVEducation.objects.filter(pk=edu_id, cv=cv).delete()
            messages.success(request, 'Đã xóa học vấn.')
            return redirect('cv_builder')

        # Xóa chứng chỉ
        if action.startswith('delete_cert_'):
            cert_id = action.replace('delete_cert_', '')
            CVCertification.objects.filter(pk=cert_id, cv=cv).delete()
            messages.success(request, 'Đã xóa chứng chỉ.')
            return redirect('cv_builder')

        # Thêm kinh nghiệm
        if action == 'add_experience':
            exp_form = CVExperienceForm(request.POST)
            if exp_form.is_valid():
                exp = exp_form.save(commit=False)
                exp.cv = cv
                exp.save()
                messages.success(request, 'Đã thêm kinh nghiệm làm việc!')
                return redirect('cv_builder')
            else:
                messages.error(request, 'Vui lòng điền đầy đủ thông tin kinh nghiệm.')

        # Thêm học vấn
        elif action == 'add_education':
            edu_form = CVEducationForm(request.POST)
            if edu_form.is_valid():
                edu = edu_form.save(commit=False)
                edu.cv = cv
                edu.save()
                messages.success(request, 'Đã thêm thông tin học vấn!')
                return redirect('cv_builder')
            else:
                messages.error(request, 'Vui lòng điền đầy đủ thông tin học vấn.')

        # Thêm chứng chỉ
        elif action == 'add_certification':
            cert_form = CVCertificationForm(request.POST)
            if cert_form.is_valid():
                cert = cert_form.save(commit=False)
                cert.cv = cv
                cert.save()
                messages.success(request, 'Đã thêm chứng chỉ!')
                return redirect('cv_builder')
            else:
                messages.error(request, 'Vui lòng điền đầy đủ thông tin chứng chỉ.')

        # Lưu thông tin tổng quan
        else:
            profile_form = CVProfileForm(request.POST, instance=cv)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Đã lưu thông tin CV!')
                return redirect('cv_builder')

    cv_form = CVProfileForm(instance=cv)
    exp_form = CVExperienceForm()
    edu_form = CVEducationForm()
    cert_form = CVCertificationForm()

    context = {
        'student': student,
        'cv': cv,
        'cv_form': cv_form,
        'exp_form': exp_form,
        'edu_form': edu_form,
        'cert_form': cert_form,
        'experiences': cv.experiences.all(),
        'educations': cv.educations.all(),
        'certifications': cv.certifications.all(),
    }
    return render(request, 'accounts/cv_builder.html', context)


@login_required
def cv_preview_view(request):
    """Xem trước CV đã tạo"""
    if request.user.role != 'student':
        return redirect('home')
    student = get_object_or_404(Student, user=request.user)
    cv = get_object_or_404(CVProfile, student=student)
    context = {
        'student': student,
        'cv': cv,
        'experiences': cv.experiences.all(),
        'educations': cv.educations.all(),
        'certifications': cv.certifications.all(),
    }
    return render(request, 'accounts/cv_preview.html', context)


@login_required
def cv_export_pdf_view(request):
    """Xuất CV ra file PDF"""
    if request.user.role != 'student':
        return redirect('home')
    student = get_object_or_404(Student, user=request.user)
    cv = get_object_or_404(CVProfile, student=student)

    context = {
        'student': student,
        'cv': cv,
        'experiences': cv.experiences.all(),
        'educations': cv.educations.all(),
        'certifications': cv.certifications.all(),
    }

    try:
        from xhtml2pdf import pisa
        from io import BytesIO

        template = get_template('accounts/cv_preview.html')
        html = template.render({**context, 'is_pdf': True})
        result = BytesIO()
        pdf = pisa.pisaDocument(BytesIO(html.encode('UTF-8')), result)

        if not pdf.err:
            safe_name = slugify(student.full_name, allow_unicode=True) or f'sinh-vien-{student.pk}'
            filename = f"CV_{safe_name}.pdf"
            response = HttpResponse(result.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        else:
            messages.error(request, 'Có lỗi khi tạo PDF. Vui lòng thử lại.')
    except ImportError:
        messages.error(request, 'Thư viện xuất PDF chưa được cài đặt. Vui lòng liên hệ admin.')

    return redirect('cv_preview')
