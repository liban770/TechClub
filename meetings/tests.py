from datetime import timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import User, UserRole
from members.models import MemberProfile
from meetings.models import Meeting, MeetingParticipant, MeetingPurpose, MeetingStatus


class MeetingsManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.organizer = User.objects.create_user(
            username='meet_org', email='meetorg@techclub.so', password='StrongPassword123!',
            role=UserRole.ORGANIZER, is_staff=True
        )
        self.u1 = User.objects.create_user(username='m1', email='m1@techclub.so', password='StrongPassword123!', role=UserRole.MEMBER)
        self.u2 = User.objects.create_user(username='m2', email='m2@techclub.so', password='StrongPassword123!', role=UserRole.MEMBER)
        self.mentor = MemberProfile.objects.create(user=self.u1, full_name='Mentor One', is_mentor=True)
        self.mentee = MemberProfile.objects.create(user=self.u2, full_name='Mentee Two', is_mentor=False)

    def test_meeting_create_edit_and_participant_swap(self):
        self.client.force_login(self.organizer)
        now = timezone.now()
        start_str = (now + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        end_str = (now + timedelta(days=1, hours=1)).strftime('%Y-%m-%dT%H:%M')

        # 1. Invalid time range (end before start) rejected cleanly
        bad_resp = self.client.post(reverse('admin_meeting_create'), {
            'title': 'Bad Time Meeting',
            'purpose': MeetingPurpose.MENTORSHIP,
            'start_datetime': end_str,
            'end_datetime': start_str,
            'venue': 'Hargeisa',
        })
        self.assertEqual(bad_resp.status_code, 302)
        self.assertFalse(Meeting.objects.filter(title='Bad Time Meeting').exists())

        # 2. Valid create with mentor + mentee
        ok_resp = self.client.post(reverse('admin_meeting_create'), {
            'title': 'Architecture Review 101',
            'purpose': MeetingPurpose.REVIEW,
            'start_datetime': start_str,
            'end_datetime': end_str,
            'venue': 'Hub Room 2',
            'mentor_id': str(self.mentor.id),
            'mentee_id': str(self.mentee.id),
        })
        self.assertEqual(ok_resp.status_code, 302)
        meeting = Meeting.objects.get(title='Architecture Review 101')
        self.assertEqual(meeting.participants.count(), 2)

        # 3. Edit swapping mentor & mentee succeeds cleanly without IntegrityError
        swap_resp = self.client.post(reverse('admin_meeting_edit', args=[meeting.id]), {
            'title': 'Architecture Review Swapped',
            'purpose': MeetingPurpose.REVIEW,
            'start_datetime': start_str,
            'end_datetime': end_str,
            'venue': 'Hub Room 2',
            'status': MeetingStatus.CONFIRMED,
            'mentor_id': str(self.mentee.id),
            'mentee_id': str(self.mentor.id),
        })
        self.assertEqual(swap_resp.status_code, 302)
        meeting.refresh_from_db()
        self.assertEqual(meeting.title, 'Architecture Review Swapped')
        self.assertEqual(meeting.participants.get(role_in_meeting='MENTOR').member, self.mentee)
        self.assertEqual(meeting.participants.get(role_in_meeting='MENTEE').member, self.mentor)

        # 4. Action & delete require POST
        self.assertEqual(self.client.get(reverse('admin_meeting_action', args=[meeting.id])).status_code, 405)
        self.client.post(reverse('admin_meeting_action', args=[meeting.id]), {'action': 'COMPLETE'})
        meeting.refresh_from_db()
        self.assertEqual(meeting.status, MeetingStatus.COMPLETED)

        self.assertEqual(self.client.get(reverse('admin_meeting_delete', args=[meeting.id])).status_code, 405)
        self.client.post(reverse('admin_meeting_delete', args=[meeting.id]))
        self.assertFalse(Meeting.objects.filter(id=meeting.id).exists())
