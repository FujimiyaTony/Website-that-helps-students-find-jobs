import re
import unicodedata

from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from .models import Job
from .forms import JobForm
from accounts.models import Employer, Student, sync_skill_tags
from applications.models import Application

from django.core.paginator import Paginator


ADVISOR_STOP_WORDS = {
    'anh', 'ban', 'biet', 'can', 'cho', 'co', 'cong', 'cua', 'em', 'giup',
    'hop', 'la', 'lam', 'minh', 'mot', 'muon', 'nao', 'nghe', 'nhung', 'o',
    'phu', 'toi', 'tim', 'tu', 'va', 'van', 'viec', 'voi',
}

ADVISOR_CATEGORIES = {
    'frontend': {
        'triggers': {'frontend', 'giao dien', 'react', 'javascript', 'html', 'css'},
        'terms': {'frontend', 'react', 'javascript', 'typescript', 'html', 'css', 'vue'},
    },
    'backend': {
        'triggers': {'backend', 'may chu', 'server', 'api', 'django', 'spring'},
        'terms': {'backend', 'python', 'django', 'java', 'spring', 'go', 'rust', 'api'},
    },
    'mobile': {
        'triggers': {'mobile', 'di dong', 'android', 'ios', 'ung dung'},
        'terms': {'mobile', 'android', 'ios', 'kotlin', 'swift', 'java'},
    },
    'data': {
        'triggers': {'data', 'du lieu', 'ai', 'machine learning', 'tri tue nhan tao'},
        'terms': {'data', 'python', 'sql', 'machine learning', 'tensorflow', 'pytorch', 'hadoop'},
    },
    'devops': {
        'triggers': {'devops', 'cloud', 'ha tang', 'docker', 'kubernetes'},
        'terms': {'devops', 'cloud', 'docker', 'kubernetes', 'linux', 'aws', 'azure', 'terraform'},
    },
    'security': {
        'triggers': {'bao mat', 'an ninh mang', 'security', 'cybersecurity'},
        'terms': {'security', 'cybersecurity', 'linux', 'penetration', 'encryption'},
    },
    'testing': {
        'triggers': {'kiem thu', 'testing', 'tester', 'qa'},
        'terms': {'testing', 'tester', 'qa', 'selenium', 'testng'},
    },
}

ADVISOR_TYPE_ALIASES = {
    'internship': ('thuc tap', 'intern'),
    'remote': ('tu xa', 'remote'),
    'parttime': ('ban thoi gian', 'part time', 'parttime'),
    'fulltime': ('toan thoi gian', 'full time', 'fulltime'),
}

ADVISOR_LOCATION_ALIASES = {
    'ho chi minh': ('hcm', 'sai gon', 'tp hcm', 'tp ho chi minh'),
    'ha noi': ('hn',),
    'da nang': ('dn',),
}


def _normalize_advisor_text(value):
    value = unicodedata.normalize('NFD', value or '')
    value = ''.join(char for char in value if unicodedata.category(char) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9+#. ]', ' ', value.lower())).strip()


def _advisor_terms(message):
    normalized = _normalize_advisor_text(message)
    terms = {
        word for word in normalized.split()
        if len(word) > 1 and word not in ADVISOR_STOP_WORDS
    }
    return normalized, terms


def _advisor_term_in_text(term, text):
    return bool(re.search(rf'(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])', text))


def _advisor_related_terms(terms):
    related = set()
    joined_terms = ' '.join(terms)
    for category in ADVISOR_CATEGORIES.values():
        if (
            any(trigger in joined_terms for trigger in category['triggers'])
            or any(term in category['terms'] for term in terms)
        ):
            related.update(category['terms'])
    return related - set(terms)


def _advisor_context_summary(context):
    parts = []
    terms = context.get('terms', [])
    if terms:
        parts.append('Kỹ năng: ' + ', '.join(terms[:6]))
    if context.get('location'):
        parts.append('Địa điểm: ' + context['location'])
    if context.get('job_type'):
        parts.append('Hình thức: ' + dict(Job.JOB_TYPE_CHOICES).get(context['job_type'], context['job_type']))
    if context.get('salary_min'):
        parts.append(f"Lương mong muốn: từ {context['salary_min'] // 1000000} triệu")
    return parts


def _advisor_suggestions(context):
    suggestions = []
    if not context.get('location'):
        suggestions.extend(['Ở Hà Nội', 'Ở Hồ Chí Minh'])
    else:
        suggestions.append('Bỏ địa điểm')
    if not context.get('job_type'):
        suggestions.extend(['Chỉ xem thực tập', 'Làm từ xa'])
    else:
        suggestions.append('Bỏ loại công việc')
    if not context.get('salary_min'):
        suggestions.append('Lương từ 15 triệu')
    else:
        suggestions.append('Bỏ mức lương')
    suggestions.extend(['Tư vấn CV', 'Xóa tiêu chí'])
    return suggestions[:5]


def _advisor_profile_terms(request):
    if not request.user.is_authenticated or request.user.role != 'student':
        return set(), None
    try:
        profile = request.user.student_profile
    except Student.DoesNotExist:
        return set(), None
    terms = {
        _normalize_advisor_text(skill)
        for skill in profile.get_skills_list()
        if skill
    }
    return terms, profile


@require_POST
def job_advisor_view(request):
    message = request.POST.get('message', '').strip()[:500]
    if not message:
        return JsonResponse(
            {'reply': 'Bạn hãy cho mình biết kỹ năng, địa điểm hoặc loại công việc mong muốn nhé.', 'jobs': []},
            status=400,
        )

    normalized_message, terms = _advisor_terms(message)
    context = request.session.get('job_advisor_context', {
        'terms': [],
        'location': '',
        'job_type': '',
        'salary_min': None,
    })
    context.setdefault('terms', [])
    context.setdefault('location', '')
    context.setdefault('job_type', '')
    context.setdefault('salary_min', None)

    if any(command in normalized_message for command in ('xoa tieu chi', 'lam lai', 'bat dau lai', 'reset')):
        context = {'terms': [], 'location': '', 'job_type': '', 'salary_min': None}
        request.session['job_advisor_context'] = context
        return JsonResponse({
            'reply': (
                'Mình đã xóa các tiêu chí trước đó. Bạn có thể bắt đầu bằng kỹ năng, ngành nghề, '
                'địa điểm, hình thức làm việc hoặc mức lương mong muốn.'
            ),
            'jobs': [],
            'context': [],
            'suggestions': ['Thực tập Python', 'Frontend React', 'Data và AI', 'Việc làm từ xa'],
        })

    if normalized_message in {'chao', 'xin chao', 'hello', 'hi'} or 'ban lam duoc gi' in normalized_message:
        return JsonResponse({
            'reply': (
                'Mình có thể tìm và so sánh việc làm, nhớ các tiêu chí qua nhiều tin nhắn, '
                'giải thích mức độ phù hợp, tư vấn kỹ năng, CV và chuẩn bị phỏng vấn. '
                'Mình không tự ứng tuyển hoặc gửi hồ sơ thay bạn.'
            ),
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc theo kỹ năng', 'Tư vấn CV', 'Chuẩn bị phỏng vấn', 'Xóa tiêu chí'],
        })

    profile_terms, profile = _advisor_profile_terms(request)
    if any(keyword in normalized_message for keyword in ('tu van cv', 'sua cv', 'ho so xin viec')):
        if profile:
            missing = []
            if not profile.skills:
                missing.append('kỹ năng')
            if not profile.bio:
                missing.append('giới thiệu bản thân')
            if not profile.cv_file:
                missing.append('tệp CV')
            detail = (
                ' Hồ sơ hiện còn thiếu: ' + ', '.join(missing) + '.'
                if missing else
                ' Hồ sơ của bạn đã có các phần cơ bản.'
            )
            reply = (
                'Để CV dễ vượt vòng lọc, hãy đặt chức danh mục tiêu ở đầu, đưa 4-6 kỹ năng sát tin tuyển dụng, '
                'mô tả dự án bằng kết quả đo được và giữ CV trong 1 trang nếu bạn chưa có nhiều kinh nghiệm.'
                + detail
            )
        else:
            reply = (
                'Một CV sinh viên tốt nên có: mục tiêu nghề nghiệp ngắn, kỹ năng liên quan, '
                '2-3 dự án có vai trò và kết quả rõ ràng, học vấn, chứng chỉ và liên kết GitHub/portfolio. '
                'Hãy điều chỉnh từ khóa trong CV theo từng tin tuyển dụng.'
            )
        return JsonResponse({
            'reply': reply,
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc hợp với kỹ năng', 'Kỹ năng nào nên học?', 'Chuẩn bị phỏng vấn'],
        })

    if any(keyword in normalized_message for keyword in ('phong van', 'interview')):
        return JsonResponse({
            'reply': (
                'Bạn nên chuẩn bị theo 4 bước: đọc lại yêu cầu công việc, chọn 2 dự án để kể theo mô hình '
                'Tình huống - Nhiệm vụ - Hành động - Kết quả, luyện phần kiến thức cốt lõi của vị trí, '
                'và chuẩn bị câu hỏi về đội ngũ, công việc hằng ngày, tiêu chí đánh giá. '
                'Khi trả lời kỹ thuật, hãy nói rõ cách suy nghĩ trước khi đưa ra kết luận.'
            ),
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc để luyện phỏng vấn', 'Tư vấn CV', 'Câu hỏi cho nhà tuyển dụng'],
        })

    if any(keyword in normalized_message for keyword in ('ky nang nao nen hoc', 'can hoc gi', 'nen hoc gi')):
        relevant_jobs = list(
            Job.objects.filter(status='active')
            .select_related('employer')
            .prefetch_related('skill_tags')[:100]
        )
        current_terms = set(context.get('terms', []))
        if current_terms:
            focused_jobs = []
            for job in relevant_jobs:
                searchable = _normalize_advisor_text(
                    f"{job.title} {job.skills_required} {job.description} {job.requirements}"
                )
                if any(_advisor_term_in_text(term, searchable) for term in current_terms):
                    focused_jobs.append(job)
            relevant_jobs = focused_jobs or relevant_jobs

        skill_counts = {}
        skill_labels = {}
        for job in relevant_jobs:
            for skill in job.get_skills_list():
                normalized_skill = _normalize_advisor_text(skill)
                if not normalized_skill:
                    continue
                skill_counts[normalized_skill] = skill_counts.get(normalized_skill, 0) + 1
                skill_labels.setdefault(normalized_skill, skill)
        top_skills = sorted(skill_counts, key=lambda skill: (-skill_counts[skill], skill))[:6]
        if top_skills:
            skill_text = ', '.join(
                f"{skill_labels[skill]} ({skill_counts[skill]} tin)"
                for skill in top_skills
            )
            reply = (
                'Dựa trên các việc đang tuyển'
                + (' gần với mục tiêu hiện tại của bạn' if current_terms else '')
                + f', các kỹ năng xuất hiện nhiều là: {skill_text}. '
                'Bạn nên chọn 2-3 kỹ năng cốt lõi để làm dự án thực tế, thay vì học dàn trải tất cả.'
            )
        else:
            reply = 'Hiện chưa đủ dữ liệu để thống kê kỹ năng. Bạn hãy cho mình biết vị trí muốn theo đuổi trước.'
        return JsonResponse({
            'reply': reply,
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc theo các kỹ năng này', 'Tư vấn CV', 'Chuẩn bị phỏng vấn'],
        })

    if any(keyword in normalized_message for keyword in ('thuong luong', 'deal luong', 'dam phan luong')):
        return JsonResponse({
            'reply': (
                'Khi thương lượng lương, hãy nêu một khoảng thay vì một con số cứng. '
                'Giải thích khoảng đó bằng kỹ năng, dự án, kinh nghiệm và mặt bằng của vị trí; '
                'sau đó hỏi rõ lương thử việc, thưởng, phụ cấp, thời gian đánh giá và tổng quyền lợi. '
                'Bạn có thể nói: “Dựa trên yêu cầu công việc và kinh nghiệm hiện có, em kỳ vọng khoảng X-Y triệu '
                'và sẵn sàng trao đổi thêm theo tổng chế độ đãi ngộ.”'
            ),
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc lương từ 15 triệu', 'Chuẩn bị phỏng vấn', 'Tư vấn CV'],
        })

    if any(keyword in normalized_message for keyword in ('cach ung tuyen', 'ung tuyen the nao', 'quy trinh ung tuyen')):
        return JsonResponse({
            'reply': (
                'Quy trình nên làm là: đọc kỹ yêu cầu, điều chỉnh CV theo từ khóa của tin, '
                'kiểm tra thông tin liên hệ, viết phần giới thiệu ngắn nêu đúng giá trị bạn mang lại, '
                'sau đó ứng tuyển và theo dõi trạng thái trong mục Đơn ứng tuyển. '
                'Không nên gửi cùng một CV chung cho mọi vị trí.'
            ),
            'jobs': [],
            'context': _advisor_context_summary(context),
            'suggestions': ['Tìm việc phù hợp', 'Tư vấn CV', 'Chuẩn bị phỏng vấn'],
        })

    if 'bo dia diem' in normalized_message or 'khong can dia diem' in normalized_message:
        context['location'] = ''
    if 'bo loai cong viec' in normalized_message or 'bo hinh thuc' in normalized_message:
        context['job_type'] = ''
    if 'bo muc luong' in normalized_message or 'khong can muc luong' in normalized_message:
        context['salary_min'] = None

    requested_type = ''
    for job_type, aliases in ADVISOR_TYPE_ALIASES.items():
        if any(alias in normalized_message for alias in aliases):
            requested_type = job_type
            context['job_type'] = job_type
            break

    locations = list(
        Job.objects.filter(status='active')
        .exclude(location='')
        .values_list('location', flat=True)
        .distinct()
    )
    requested_location = next(
        (location for location in locations if _normalize_advisor_text(location) in normalized_message),
        '',
    )
    if not requested_location:
        for location in locations:
            normalized_location = _normalize_advisor_text(location)
            aliases = ADVISOR_LOCATION_ALIASES.get(normalized_location, ())
            if any(alias in normalized_message for alias in aliases):
                requested_location = location
                break
    if requested_location:
        context['location'] = requested_location

    salary_match = re.search(
        r'(?:luong\s*)?(?:tu|tren|it nhat|toi thieu)?\s*(\d+(?:[.,]\d+)?)\s*(?:trieu|m)\b',
        normalized_message,
    )
    if salary_match and any(keyword in normalized_message for keyword in ('luong', 'trieu', 'm')):
        salary_millions = float(salary_match.group(1).replace(',', '.'))
        if 1 <= salary_millions <= 200:
            context['salary_min'] = int(salary_millions * 1000000)

    match_terms = set(terms)
    active_location = context.get('location', '')
    active_type = context.get('job_type', '')
    if active_location:
        match_terms.difference_update(_normalize_advisor_text(active_location).split())
        match_terms.difference_update(ADVISOR_LOCATION_ALIASES.get(_normalize_advisor_text(active_location), ()))
    if active_type:
        for alias in ADVISOR_TYPE_ALIASES[active_type]:
            match_terms.difference_update(alias.split())
    match_terms.difference_update({
        'bo', 'chi', 'dia', 'diem', 'hinh', 'thuc', 'khong', 'luong', 'muc',
        'loai', 'thay', 'bang', 'sang', 'tren', 'trieu', 'tu', 'xem',
    })
    match_terms = {term for term in match_terms if not re.fullmatch(r'\d+(?:[.,]\d+)?', term)}

    if match_terms:
        if any(keyword in normalized_message for keyword in ('thay ', 'chuyen sang', 'chi can')):
            context['terms'] = sorted(match_terms)[:16]
        else:
            context['terms'] = sorted(set(context.get('terms', [])) | match_terms)[:16]

    request.session['job_advisor_context'] = context
    active_terms = set(context.get('terms', []))
    related_terms = _advisor_related_terms(active_terms)
    active_location = context.get('location', '')
    active_type = context.get('job_type', '')
    active_salary = context.get('salary_min')

    ranked_jobs = []
    jobs = Job.objects.filter(status='active').select_related('employer').prefetch_related('skill_tags')[:100]
    for job in jobs:
        title = _normalize_advisor_text(job.title)
        skills = _normalize_advisor_text(' '.join(job.get_skills_list()))
        description = _normalize_advisor_text(f'{job.description} {job.requirements}')
        company = _normalize_advisor_text(job.employer.company_name)
        location = _normalize_advisor_text(job.location)
        score = 0
        reasons = []
        matched_terms = []

        for term in active_terms:
            matched = False
            if _advisor_term_in_text(term, title):
                score += 6
                matched = True
            if _advisor_term_in_text(term, skills):
                score += 5
                matched = True
            if _advisor_term_in_text(term, company):
                score += 3
                matched = True
            if _advisor_term_in_text(term, description):
                score += 2
                matched = True
            if _advisor_term_in_text(term, location):
                score += 2
                matched = True
            if matched:
                matched_terms.append(term)
        for term in related_terms:
            if (
                _advisor_term_in_text(term, title)
                or _advisor_term_in_text(term, skills)
                or _advisor_term_in_text(term, description)
            ):
                score += 1
        for term in profile_terms:
            if term and (
                _advisor_term_in_text(term, title)
                or _advisor_term_in_text(term, skills)
            ):
                score += 3
        if matched_terms:
            reasons.append('Khớp kỹ năng: ' + ', '.join(matched_terms[:4]))
        if active_type:
            if job.job_type == active_type:
                score += 8
                reasons.append('Đúng hình thức ' + job.get_job_type_display().lower())
            else:
                score -= 3
        if active_location:
            if _normalize_advisor_text(active_location) in location:
                score += 8
                reasons.append('Đúng địa điểm mong muốn')
            else:
                score -= 2
        if active_salary:
            if job.salary_max and job.salary_max >= active_salary:
                score += 6
                reasons.append(f'Khung lương đạt từ {active_salary // 1000000} triệu')
            elif job.salary_min and job.salary_min >= active_salary:
                score += 6
                reasons.append(f'Mức lương đạt từ {active_salary // 1000000} triệu')
            else:
                score -= 3
        profile_matches = [
            term for term in profile_terms
            if term and (
                _advisor_term_in_text(term, title)
                or _advisor_term_in_text(term, skills)
            )
        ]
        if profile_matches:
            reasons.append('Hợp hồ sơ: ' + ', '.join(profile_matches[:3]))

        criteria_weight = (
            (10 if active_terms else 0)
            + (4 if active_type else 0)
            + (4 if active_location else 0)
            + (3 if active_salary else 0)
        )
        match_percent = 58 if not criteria_weight else min(97, max(42, 58 + score * 2))
        ranked_jobs.append({
            'score': score,
            'job': job,
            'reasons': reasons or ['Đang tuyển và có thông tin phù hợp để bạn tham khảo'],
            'matched_terms': matched_terms,
            'match_percent': match_percent,
        })

    ranked_jobs.sort(key=lambda item: (item['score'], item['job'].created_at), reverse=True)
    positive_matches = [item for item in ranked_jobs if item['score'] > 0]
    exact_matches = [
        item for item in positive_matches
        if (not active_type or item['job'].job_type == active_type)
        and (
            not active_location
            or _normalize_advisor_text(active_location) in _normalize_advisor_text(item['job'].location)
        )
        and (
            not active_terms or bool(item['matched_terms'])
        )
        and (
            not active_salary
            or (item['job'].salary_max and item['job'].salary_max >= active_salary)
            or (item['job'].salary_min and item['job'].salary_min >= active_salary)
        )
    ]
    related_matches = [item for item in positive_matches if item not in exact_matches]
    recommendations = (exact_matches + related_matches or ranked_jobs)[:3]

    jobs_payload = []
    for item in recommendations:
        job = item['job']
        job_skills = job.get_skills_list()
        jobs_payload.append({
            'title': job.title,
            'company': job.employer.company_name,
            'location': job.location,
            'job_type': job.get_job_type_display(),
            'salary': job.get_salary_display(),
            'url': reverse('job_detail', args=[job.pk]),
            'match_percent': item['match_percent'],
            'reasons': item['reasons'][:3],
            'skills': job_skills[:5],
            'deadline': job.deadline.strftime('%d/%m/%Y') if job.deadline else '',
        })

    criteria = []
    if active_location:
        criteria.append(f'tại {active_location}')
    if active_type:
        criteria.append(dict(Job.JOB_TYPE_CHOICES).get(active_type, active_type))
    if active_terms:
        criteria.append('theo kỹ năng bạn mô tả')
    if active_salary:
        criteria.append(f'lương từ {active_salary // 1000000} triệu')

    if exact_matches:
        reply = f'Mình tìm thấy {len(exact_matches)} cơ hội khớp trực tiếp'
        if criteria:
            reply += ' ' + ', '.join(criteria)
        if len(exact_matches) < len(recommendations):
            reply += '. Mình bổ sung thêm lựa chọn gần nhất để bạn dễ so sánh:'
        else:
            reply += '. Đây là các lựa chọn nổi bật nhất:'
    elif positive_matches:
        reply = 'Mình chưa thấy việc khớp toàn bộ tiêu chí, nhưng có một số lựa chọn gần với nhu cầu của bạn:'
    else:
        reply = (
            'Mình chưa thấy kết quả khớp hoàn toàn, nên đã chọn 3 việc đang tuyển gần nhất. '
            'Bạn có thể nói rõ thêm kỹ năng, địa điểm hoặc mong muốn thực tập/toàn thời gian.'
        )

    return JsonResponse({
        'reply': reply,
        'jobs': jobs_payload,
        'context': _advisor_context_summary(context),
        'suggestions': _advisor_suggestions(context),
    })


def home_view(request):
    jobs_list = Job.objects.filter(status='active').select_related('employer').prefetch_related('applications')
    map_employers = (
        Employer.objects.filter(is_verified=True)
        .exclude(address='')
        .annotate(active_job_count=Count('jobs', filter=Q(jobs__status='active')))
        .filter(active_job_count__gt=0)
        .order_by('-active_job_count', 'company_name')[:6]
    )
    
    query = request.GET.get('q', '')
    location = request.GET.get('location', '')
    job_type = request.GET.get('job_type', '')
    
    if query:
        jobs_list = jobs_list.filter(
            Q(title__icontains=query)
            | Q(skills_required__icontains=query)
            | Q(skill_tags__name__icontains=query)
            | Q(employer__company_name__icontains=query)
        ).distinct()
    if location:
        jobs_list = jobs_list.filter(location__icontains=location)
    if job_type:
        jobs_list = jobs_list.filter(job_type=job_type)
        
    paginator = Paginator(jobs_list, 12) # 12 jobs per page
    page_number = request.GET.get('page')
    jobs = paginator.get_page(page_number)
    
    total_active_jobs = Job.objects.filter(status='active').count()
    context = {
        'jobs': jobs,
        'query': query,
        'location': location,
        'job_type': job_type,
        'total_jobs': total_active_jobs,
        'total_students': Student.objects.filter(user__is_active=True).count(),
        'total_employers': Employer.objects.filter(is_verified=True).count(),
        'total_all_jobs': Job.objects.exclude(status='rejected').count(),
        'total_applications': Application.objects.count(),
        'map_employers': map_employers,
    }
    return render(request, 'jobs/home.html', context)


def job_detail_view(request, pk):
    job = get_object_or_404(Job, pk=pk, status='active')
    has_applied = False
    is_saved = False
    
    if request.user.is_authenticated and request.user.role == 'student':
        try:
            profile = request.user.student_profile
            has_applied = profile.applications.filter(job=job).exists()
            is_saved = profile.saved_jobs.filter(job=job).exists()
        except Student.DoesNotExist:
            pass
    
    related_jobs = Job.objects.filter(status='active', employer=job.employer).exclude(pk=pk)[:3]
    return render(request, 'jobs/detail.html', {'job': job, 'has_applied': has_applied, 'is_saved': is_saved, 'related_jobs': related_jobs})


@login_required
def post_job_view(request):
    if request.user.role != 'employer':
        messages.error(request, 'Chỉ doanh nghiệp mới có thể đăng tin tuyển dụng.')
        return redirect('home')
    
    employer = get_object_or_404(Employer, user=request.user)

    if not employer.is_verified:
        messages.warning(request, 'Tài khoản doanh nghiệp cần được xác minh trước khi đăng tin tuyển dụng.')
        return redirect('manage_jobs')
    
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.employer = employer
            job.save()
            sync_skill_tags(job, job.skills_required)
            messages.success(request, 'Đăng tin tuyển dụng thành công! Tin đang chờ duyệt.')
            return redirect('manage_jobs')
    else:
        form = JobForm()
    
    return render(request, 'jobs/post_job.html', {'form': form})


@login_required
def manage_jobs_view(request):
    if request.user.role != 'employer':
        return redirect('home')
    
    employer = get_object_or_404(Employer, user=request.user)
    jobs = employer.jobs.annotate(application_count=Count('applications'))
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        jobs = jobs.filter(status=status_filter)
    
    stats = {
        'total': employer.jobs.count(),
        'active': employer.jobs.filter(status='active').count(),
        'pending': employer.jobs.filter(status='pending').count(),
        'closed': employer.jobs.filter(status='closed').count(),
        'rejected': employer.jobs.filter(status='rejected').count(),
        'total_applications': employer.jobs.aggregate(total=Count('applications'))['total'] or 0,
    }
    return render(request, 'jobs/manage_jobs.html', {
        'jobs': jobs,
        'stats': stats,
        'status_filter': status_filter,
        'employer': employer,
    })


@login_required
def edit_job_view(request, pk):
    if request.user.role != 'employer':
        return redirect('home')
    employer = get_object_or_404(Employer, user=request.user)
    if not employer.is_verified:
        messages.warning(request, 'Tài khoản doanh nghiệp cần được xác minh trước khi chỉnh sửa tin.')
        return redirect('manage_jobs')
    job = get_object_or_404(Job, pk=pk, employer=employer)
    
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            job = form.save(commit=False)
            needs_review = form.has_changed() and job.status != 'pending'
            if needs_review:
                job.status = 'pending'
                job.rejection_reason = ''
                job.reviewed_by = None
                job.reviewed_at = None
            job.save()
            sync_skill_tags(job, job.skills_required)
            if needs_review:
                messages.success(
                    request,
                    'Đã cập nhật tin tuyển dụng. Nội dung mới đang chờ quản trị viên duyệt lại.',
                )
            else:
                messages.success(request, 'Cập nhật tin tuyển dụng thành công!')
            return redirect('manage_jobs')
    else:
        form = JobForm(instance=job)
    
    return render(request, 'jobs/post_job.html', {'form': form, 'job': job, 'is_edit': True})


@login_required
@require_POST
def delete_job_view(request, pk):
    if request.user.role != 'employer':
        return redirect('home')
    employer = get_object_or_404(Employer, user=request.user)
    job = get_object_or_404(Job, pk=pk, employer=employer)
    job.status = 'closed'
    job.save(update_fields=['status'])
    messages.success(request, 'Đã đóng tin tuyển dụng. Lịch sử ứng tuyển vẫn được giữ lại.')
    return redirect('manage_jobs')


@login_required
def search_candidates_view(request):
    if request.user.role != 'employer':
        return redirect('home')
    
    employer = get_object_or_404(Employer, user=request.user)
    if not employer.is_verified:
        messages.warning(request, 'Tài khoản doanh nghiệp cần được xác minh trước khi tìm ứng viên.')
        return redirect('manage_jobs')

    from accounts.models import Student
    students = Student.objects.select_related('user').filter(user__is_active=True)
    
    major = request.GET.get('major', '')
    skills = request.GET.get('skills', '')
    gpa_min = request.GET.get('gpa_min', '')
    
    if major:
        students = students.filter(major__icontains=major)
    if skills:
        students = students.filter(Q(skills__icontains=skills) | Q(skill_tags__name__icontains=skills)).distinct()
    if gpa_min:
        try:
            students = students.filter(gpa__gte=float(gpa_min))
        except ValueError:
            pass
    
    return render(request, 'jobs/search_candidates.html', {'students': students, 'major': major, 'skills': skills, 'gpa_min': gpa_min})
