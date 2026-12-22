from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Max, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import Employer, Student

from .models import Conversation, DirectMessage


def _is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def _serialize_message(message, user):
    return {
        'id': message.pk,
        'body': message.body,
        'is_mine': message.sender_id == user.pk,
        'created_at': timezone.localtime(message.created_at).strftime(
            '%H:%M %d/%m/%Y'
        ),
        'is_read': bool(message.read_at),
    }


def _participant_conversations(user):
    if user.role == 'student':
        participant_filter = Q(student__user=user)
    elif user.role == 'employer':
        participant_filter = Q(employer__user=user)
    else:
        return Conversation.objects.none()

    return (
        Conversation.objects.filter(participant_filter)
        .select_related('student', 'student__user', 'employer', 'employer__user')
        .annotate(
            unread_count=Count(
                'messages',
                filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=user),
            )
        )
        .prefetch_related(
            Prefetch(
                'messages',
                queryset=DirectMessage.objects.order_by('-created_at'),
                to_attr='recent_messages',
            )
        )
    )


def _decorate_conversations(conversations, user):
    rows = list(conversations)
    for conversation in rows:
        if user.role == 'student':
            conversation.display_name = conversation.employer.company_name
            conversation.display_subtitle = conversation.employer.industry or 'Nhà tuyển dụng'
            conversation.display_image = conversation.employer.logo.url if conversation.employer.logo else ''
        else:
            conversation.display_name = conversation.student.full_name
            conversation.display_subtitle = conversation.student.major or 'Sinh viên'
            conversation.display_image = conversation.student.avatar.url if conversation.student.avatar else ''
        conversation.display_initial = conversation.display_name[:1].upper()
        conversation.last_message = (
            conversation.recent_messages[0]
            if conversation.recent_messages
            else None
        )
    return rows


@login_required
def inbox_view(request):
    if request.user.role not in {'student', 'employer'}:
        return redirect('home')

    conversations = _decorate_conversations(
        _participant_conversations(request.user),
        request.user,
    )
    return render(request, 'conversations/inbox.html', {
        'conversations': conversations,
    })


@login_required
@require_POST
def start_with_student_view(request, student_pk):
    if request.user.role != 'employer':
        return redirect('home')

    employer = get_object_or_404(Employer, user=request.user)
    if not employer.is_verified:
        messages.warning(request, 'Doanh nghiệp cần được xác minh trước khi nhắn tin.')
        return redirect('manage_jobs')

    student = get_object_or_404(
        Student.objects.select_related('user'),
        pk=student_pk,
        user__is_active=True,
    )
    conversation, _ = Conversation.objects.get_or_create(
        student=student,
        employer=employer,
    )
    return redirect('conversation_detail', pk=conversation.pk)


@login_required
@require_POST
def start_with_employer_view(request, employer_pk):
    if request.user.role != 'student':
        return redirect('home')

    student = get_object_or_404(Student, user=request.user)
    employer = get_object_or_404(
        Employer.objects.select_related('user'),
        pk=employer_pk,
        is_verified=True,
        user__is_active=True,
    )
    conversation, _ = Conversation.objects.get_or_create(
        student=student,
        employer=employer,
    )
    return redirect('conversation_detail', pk=conversation.pk)


@login_required
def conversation_detail_view(request, pk):
    if request.user.role not in {'student', 'employer'}:
        return redirect('home')

    conversation = get_object_or_404(
        _participant_conversations(request.user),
        pk=pk,
    )

    if request.method == 'POST':
        if request.user.role == 'employer' and not conversation.employer.is_verified:
            error = 'Doanh nghiệp chưa được xác minh nên không thể gửi tin nhắn.'
            if _is_ajax(request):
                return JsonResponse({'error': error}, status=403)
            messages.error(request, error)
            return redirect('conversation_detail', pk=conversation.pk)

        body = request.POST.get('body', '').strip()
        if not body:
            error = 'Tin nhắn không được để trống.'
        elif len(body) > 2000:
            error = 'Tin nhắn không được vượt quá 2000 ký tự.'
        else:
            error = ''
            with transaction.atomic():
                direct_message = DirectMessage.objects.create(
                    conversation=conversation,
                    sender=request.user,
                    body=body,
                )
                Conversation.objects.filter(pk=conversation.pk).update(
                    updated_at=timezone.now()
                )
            if _is_ajax(request):
                return JsonResponse(
                    {'message': _serialize_message(direct_message, request.user)},
                    status=201,
                )
            return redirect('conversation_detail', pk=conversation.pk)

        if _is_ajax(request):
            return JsonResponse({'error': error}, status=400)
        messages.error(request, error)

    DirectMessage.objects.filter(
        conversation=conversation,
        read_at__isnull=True,
    ).exclude(sender=request.user).update(read_at=timezone.now())

    if request.user.role == 'student':
        other_name = conversation.employer.company_name
        other_subtitle = conversation.employer.industry or 'Nhà tuyển dụng'
        other_image = conversation.employer.logo.url if conversation.employer.logo else ''
    else:
        other_name = conversation.student.full_name
        other_subtitle = conversation.student.major or 'Sinh viên'
        other_image = conversation.student.avatar.url if conversation.student.avatar else ''

    sidebar_conversations = _decorate_conversations(
        _participant_conversations(request.user),
        request.user,
    )
    chat_messages = conversation.messages.select_related('sender').all()
    last_message_id = (
        conversation.messages.order_by('-pk')
        .values_list('pk', flat=True)
        .first()
        or 0
    )

    return render(request, 'conversations/detail.html', {
        'conversation': conversation,
        'conversations': sidebar_conversations,
        'chat_messages': chat_messages,
        'other_name': other_name,
        'other_subtitle': other_subtitle,
        'other_image': other_image,
        'last_message_id': last_message_id,
    })


@login_required
@require_GET
def conversation_updates_view(request, pk):
    if request.user.role not in {'student', 'employer'}:
        return JsonResponse({'error': 'Không có quyền truy cập.'}, status=403)

    conversation = get_object_or_404(
        _participant_conversations(request.user),
        pk=pk,
    )
    try:
        after_id = max(int(request.GET.get('after', 0)), 0)
    except (TypeError, ValueError):
        return JsonResponse({'error': 'Mốc tin nhắn không hợp lệ.'}, status=400)

    new_messages = list(
        conversation.messages.select_related('sender')
        .filter(pk__gt=after_id)
        .order_by('pk')[:200]
    )
    mark_read = request.GET.get('mark_read', '1') == '1'
    incoming_ids = {
        message.pk
        for message in new_messages
        if (
            mark_read
            and message.sender_id != request.user.pk
            and message.read_at is None
        )
    }
    if incoming_ids:
        read_at = timezone.now()
        DirectMessage.objects.filter(pk__in=incoming_ids).update(read_at=read_at)
        for message in new_messages:
            if message.pk in incoming_ids:
                message.read_at = read_at

    read_up_to = (
        conversation.messages.filter(
            sender=request.user,
            read_at__isnull=False,
        )
        .aggregate(last_id=Max('pk'))['last_id']
        or 0
    )
    response = JsonResponse({
        'messages': [
            _serialize_message(message, request.user)
            for message in new_messages
        ],
        'latest_id': new_messages[-1].pk if new_messages else after_id,
        'read_up_to': read_up_to,
    })
    response['Cache-Control'] = 'no-store'
    return response
