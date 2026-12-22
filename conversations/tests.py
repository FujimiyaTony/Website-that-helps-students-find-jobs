from django.test import TestCase
from django.urls import reverse

from accounts.models import Employer, Student, User
from applications.models import Application
from jobs.models import Job

from .models import Conversation, DirectMessage


class ConversationFlowTests(TestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='SecurePass938!',
            role='student',
        )
        self.student = Student.objects.create(
            user=self.student_user,
            full_name='Nguyễn Văn An',
            major='Công nghệ thông tin',
        )
        self.employer_user = User.objects.create_user(
            email='employer@example.com',
            password='SecurePass938!',
            role='employer',
        )
        self.employer = Employer.objects.create(
            user=self.employer_user,
            company_name='KGU Tech',
            industry='Công nghệ',
            is_verified=True,
        )

    def test_employer_and_student_reuse_one_conversation(self):
        self.client.force_login(self.employer_user)
        employer_response = self.client.post(
            reverse('start_conversation_student', args=[self.student.pk])
        )
        conversation = Conversation.objects.get()
        self.assertRedirects(
            employer_response,
            reverse('conversation_detail', args=[conversation.pk]),
        )

        self.client.force_login(self.student_user)
        student_response = self.client.post(
            reverse('start_conversation_employer', args=[self.employer.pk])
        )

        self.assertRedirects(
            student_response,
            reverse('conversation_detail', args=[conversation.pk]),
        )
        self.assertEqual(Conversation.objects.count(), 1)

    def test_start_conversation_only_accepts_post(self):
        self.client.force_login(self.student_user)

        response = self.client.get(
            reverse('start_conversation_employer', args=[self.employer.pk])
        )

        self.assertEqual(response.status_code, 405)
        self.assertFalse(Conversation.objects.exists())

    def test_both_participants_can_send_messages(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        detail_url = reverse('conversation_detail', args=[conversation.pk])

        self.client.force_login(self.student_user)
        self.client.post(detail_url, {'body': 'Em muốn hỏi thêm về vị trí này.'})

        self.client.force_login(self.employer_user)
        self.client.post(detail_url, {'body': 'Cảm ơn em, công ty sẽ phản hồi sớm.'})

        self.assertEqual(
            list(conversation.messages.values_list('sender_id', flat=True)),
            [self.student_user.pk, self.employer_user.pk],
        )

    def test_ajax_send_returns_message_without_redirect(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        self.client.force_login(self.student_user)

        response = self.client.post(
            reverse('conversation_detail', args=[conversation.pk]),
            {'body': 'Tin nhắn gửi nền'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            HTTP_ACCEPT='application/json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['message']['body'], 'Tin nhắn gửi nền')
        self.assertTrue(response.json()['message']['is_mine'])
        self.assertEqual(conversation.messages.count(), 1)

    def test_updates_returns_only_new_messages_and_marks_them_read(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        old_message = DirectMessage.objects.create(
            conversation=conversation,
            sender=self.employer_user,
            body='Tin cũ',
        )
        new_message = DirectMessage.objects.create(
            conversation=conversation,
            sender=self.employer_user,
            body='Tin mới',
        )
        self.client.force_login(self.student_user)

        response = self.client.get(
            reverse('conversation_updates', args=[conversation.pk]),
            {'after': old_message.pk},
        )

        new_message.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [message['id'] for message in response.json()['messages']],
            [new_message.pk],
        )
        self.assertIsNotNone(new_message.read_at)
        self.assertIsNone(
            DirectMessage.objects.get(pk=old_message.pk).read_at
        )

    def test_updates_reports_read_receipt_to_sender(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        sent_message = DirectMessage.objects.create(
            conversation=conversation,
            sender=self.student_user,
            body='Bạn đã xem chưa?',
        )
        self.client.force_login(self.employer_user)
        self.client.get(
            reverse('conversation_updates', args=[conversation.pk]),
            {'after': 0},
        )

        self.client.force_login(self.student_user)
        response = self.client.get(
            reverse('conversation_updates', args=[conversation.pk]),
            {'after': sent_message.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['read_up_to'], sent_message.pk)

    def test_unrelated_user_cannot_fetch_message_updates(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        other_user = User.objects.create_user(
            email='outsider@example.com',
            password='SecurePass938!',
            role='student',
        )
        Student.objects.create(user=other_user, full_name='Người ngoài')
        self.client.force_login(other_user)

        response = self.client.get(
            reverse('conversation_updates', args=[conversation.pk]),
            {'after': 0},
        )

        self.assertEqual(response.status_code, 404)

    def test_opening_conversation_marks_incoming_messages_as_read(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        direct_message = DirectMessage.objects.create(
            conversation=conversation,
            sender=self.student_user,
            body='Tin nhắn mới',
        )
        self.client.force_login(self.employer_user)

        response = self.client.get(
            reverse('conversation_detail', args=[conversation.pk])
        )

        direct_message.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(direct_message.read_at)
        self.assertEqual(response.context['unread_message_count'], 0)

    def test_unrelated_user_cannot_open_conversation(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        other_user = User.objects.create_user(
            email='other-student@example.com',
            password='SecurePass938!',
            role='student',
        )
        Student.objects.create(user=other_user, full_name='Sinh viên khác')
        self.client.force_login(other_user)

        response = self.client.get(
            reverse('conversation_detail', args=[conversation.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_unverified_employer_cannot_start_conversation(self):
        unverified_user = User.objects.create_user(
            email='unverified@example.com',
            password='SecurePass938!',
            role='employer',
        )
        Employer.objects.create(
            user=unverified_user,
            company_name='Chưa xác minh',
            is_verified=False,
        )
        self.client.force_login(unverified_user)

        response = self.client.post(
            reverse('start_conversation_student', args=[self.student.pk])
        )

        self.assertRedirects(response, reverse('manage_jobs'))
        self.assertFalse(Conversation.objects.filter(
            employer__user=unverified_user,
        ).exists())

    def test_empty_and_overlong_messages_are_rejected(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        detail_url = reverse('conversation_detail', args=[conversation.pk])
        self.client.force_login(self.student_user)

        empty_response = self.client.post(detail_url, {'body': '   '})
        long_response = self.client.post(detail_url, {'body': 'x' * 2001})

        self.assertEqual(empty_response.status_code, 200)
        self.assertEqual(long_response.status_code, 200)
        self.assertFalse(conversation.messages.exists())

    def test_inbox_displays_unread_count(self):
        conversation = Conversation.objects.create(
            student=self.student,
            employer=self.employer,
        )
        DirectMessage.objects.create(
            conversation=conversation,
            sender=self.employer_user,
            body='Mời bạn trao đổi thêm.',
        )
        self.client.force_login(self.student_user)

        response = self.client.get(reverse('inbox'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['unread_message_count'], 1)
        self.assertContains(response, 'Mời bạn trao đổi thêm.')


class ConversationEntryPointTests(TestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            email='student-entry@example.com',
            password='SecurePass938!',
            role='student',
        )
        self.student = Student.objects.create(
            user=self.student_user,
            full_name='Trần Minh Anh',
        )
        self.employer_user = User.objects.create_user(
            email='employer-entry@example.com',
            password='SecurePass938!',
            role='employer',
        )
        self.employer = Employer.objects.create(
            user=self.employer_user,
            company_name='Kiên Giang Digital',
            is_verified=True,
        )
        self.job = Job.objects.create(
            employer=self.employer,
            title='Thực tập sinh Python',
            description='Phát triển sản phẩm web.',
            location='Kiên Giang',
            status='active',
        )
        Application.objects.create(student=self.student, job=self.job)

    def test_student_pages_render_employer_message_action(self):
        self.client.force_login(self.student_user)
        expected_url = reverse(
            'start_conversation_employer',
            args=[self.employer.pk],
        )

        detail_response = self.client.get(
            reverse('job_detail', args=[self.job.pk])
        )
        applications_response = self.client.get(reverse('my_applications'))

        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(applications_response.status_code, 200)
        self.assertContains(detail_response, expected_url)
        self.assertContains(applications_response, expected_url)

    def test_employer_pages_render_student_message_action(self):
        self.client.force_login(self.employer_user)
        expected_url = reverse(
            'start_conversation_student',
            args=[self.student.pk],
        )

        search_response = self.client.get(reverse('search_candidates'))
        applications_response = self.client.get(
            reverse('job_applications', args=[self.job.pk])
        )

        self.assertEqual(search_response.status_code, 200)
        self.assertEqual(applications_response.status_code, 200)
        self.assertContains(search_response, expected_url)
        self.assertContains(applications_response, expected_url)

    def test_homepage_renders_repositioned_notes_and_chat_context(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'hero-note-row')
        self.assertContains(response, 'career-chat-context')
