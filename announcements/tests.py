from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User, UserRole
from announcements.models import Announcement, AnnouncementCategory, AnnouncementAudience, PublicationStatus


class AnnouncementsManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.organizer = User.objects.create_user(
            username='ann_org', email='annorg@techclub.so', password='StrongPassword123!',
            role=UserRole.ORGANIZER, is_staff=True
        )
        self.member = User.objects.create_user(
            username='ann_mem', email='annmem@techclub.so', password='StrongPassword123!',
            role=UserRole.MEMBER
        )

    def test_announcement_crud_and_access_control(self):
        # Non-organizer cannot access admin announcements
        self.client.force_login(self.member)
        denied = self.client.get(reverse('admin_announcements'))
        self.assertEqual(denied.status_code, 302)

        # Organizer creates announcement
        self.client.force_login(self.organizer)
        create_resp = self.client.post(reverse('admin_announcement_create'), {
            'title': 'Cohort 3 Launch',
            'content': 'Applications are now open for Cohort 3!',
            'category': AnnouncementCategory.NEWS,
            'audience': AnnouncementAudience.ALL,
            'is_pinned': 'on',
        })
        self.assertEqual(create_resp.status_code, 302)
        ann = Announcement.objects.get(title='Cohort 3 Launch')
        self.assertTrue(ann.is_pinned)

        # Edit announcement
        self.client.post(reverse('admin_announcement_edit', args=[ann.id]), {
            'title': 'Cohort 3 Updated',
            'content': 'Updated details',
            'category': AnnouncementCategory.EVENT,
            'audience': AnnouncementAudience.MEMBERS,
        })
        ann.refresh_from_db()
        self.assertEqual(ann.title, 'Cohort 3 Updated')
        self.assertFalse(ann.is_pinned)

        # Action requires POST
        self.assertEqual(self.client.get(reverse('admin_announcement_action', args=[ann.id])).status_code, 405)

        # Pin, Archive, Delete
        self.client.post(reverse('admin_announcement_action', args=[ann.id]), {'action': 'TOGGLE_PIN'})
        ann.refresh_from_db()
        self.assertTrue(ann.is_pinned)

        self.client.post(reverse('admin_announcement_action', args=[ann.id]), {'action': 'ARCHIVE'})
        ann.refresh_from_db()
        self.assertEqual(ann.publication_status, PublicationStatus.ARCHIVED)

        self.client.post(reverse('admin_announcement_action', args=[ann.id]), {'action': 'DELETE'})
        self.assertFalse(Announcement.objects.filter(id=ann.id).exists())
