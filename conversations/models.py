from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from accounts.models import Employer, Student


class Conversation(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='conversations',
    )
    employer = models.ForeignKey(
        Employer,
        on_delete=models.CASCADE,
        related_name='conversations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chat_conversations'
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'employer'],
                name='unique_student_employer_conversation',
            ),
        ]

    def __str__(self):
        return f'{self.student.full_name} - {self.employer.company_name}'

    def includes_user(self, user):
        return user.pk in {self.student.user_id, self.employer.user_id}


class DirectMessage(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_direct_messages',
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'chat_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(
                fields=['conversation', 'created_at'],
                name='chat_conversation_created_idx',
            ),
            models.Index(
                fields=['read_at'],
                name='chat_unread_idx',
            ),
        ]

    def clean(self):
        if self.conversation_id and self.sender_id:
            if not self.conversation.includes_user(self.sender):
                raise ValidationError('Người gửi không thuộc cuộc trò chuyện này.')

    def __str__(self):
        return f'{self.sender.email}: {self.body[:40]}'
