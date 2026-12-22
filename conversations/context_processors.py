from django.db.models import Q

from .models import DirectMessage


def unread_messages(request):
    user = request.user
    if not user.is_authenticated or user.role not in {'student', 'employer'}:
        return {'unread_message_count': 0}

    participant_filter = (
        Q(conversation__student__user=user)
        if user.role == 'student'
        else Q(conversation__employer__user=user)
    )
    count = (
        DirectMessage.objects.filter(
            participant_filter,
            read_at__isnull=True,
        )
        .exclude(sender=user)
        .count()
    )
    return {'unread_message_count': count}
