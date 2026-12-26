import json
from django.test import TestCase, Client
from django.urls import reverse
from django.core.cache import cache
from accounts.models import User, UserRole
from announcements.models import Announcement, AnnouncementAudience, PublicationStatus
from applications.models import Application, ApplicationStatus
from dashboard.models import PartnershipInquiry, CorporatePartner, PartnerStatus, PartnerTier
from dashboard.context_processors import GLOBAL_STATS_CACHE_KEY
from members.models import MemberProfile


class DashboardSecurityAndAnalyticsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.organizer = User.objects.create_user(
            username='dash_org', email='dashorg@techclub.so', password='StrongPassword123!',
            role=UserRole.ORGANIZER, is_staff=True, is_superuser=True
        )
        self.member = User.objects.create_user(
            username='dash_mem', email='dashmem@techclub.so', password='StrongPassword123!',
            role=UserRole.MEMBER
        )
        self.member_profile = MemberProfile.objects.create(
            user=self.member, full_name='Dashboard Member', is_mentor=False
        )

    def test_homepage_filters_announcements_by_audience(self):
        Announcement.objects.create(
            title='Public News Item', content='Visible to all',
            audience=AnnouncementAudience.ALL, publication_status=PublicationStatus.PUBLISHED
        )
        Announcement.objects.create(
            title='Members Secret Item', content='Members only',
            audience=AnnouncementAudience.MEMBERS, publication_status=PublicationStatus.PUBLISHED
        )
        Announcement.objects.create(
            title='Organizers Only Item', content='Internal ops',
            audience=AnnouncementAudience.ORGANIZERS, publication_status=PublicationStatus.PUBLISHED
        )

        # Anonymous user only receives ALL announcements in homepage context
        anon_resp = self.client.get(reverse('home'))
        self.assertEqual(anon_resp.status_code, 200)
        anon_titles = [a.title for a in anon_resp.context['announcements']]
        self.assertIn('Public News Item', anon_titles)
        self.assertNotIn('Members Secret Item', anon_titles)
        self.assertNotIn('Organizers Only Item', anon_titles)

        # Member sees ALL + MEMBERS, not ORGANIZERS
        self.client.force_login(self.member)
        mem_resp = self.client.get(reverse('member_dashboard'))
        self.assertEqual(mem_resp.status_code, 200)
        mem_titles = [a.title for a in mem_resp.context['announcements']]
        self.assertIn('Public News Item', mem_titles)
        self.assertIn('Members Secret Item', mem_titles)
        self.assertNotIn('Organizers Only Item', mem_titles)
        self.assertContains(mem_resp, 'Public News Item')
        self.assertContains(mem_resp, 'Members Secret Item')
        self.assertNotContains(mem_resp, 'Organizers Only Item')

    def test_backup_download_requires_post_and_redacts_secrets(self):
        self.member.generate_activation_token()
        self.member.generate_otp()
        self.client.force_login(self.organizer)

        # GET must be rejected (405)
        get_resp = self.client.get(reverse('admin_backup_download'))
        self.assertEqual(get_resp.status_code, 405)

        # POST returns valid JSON with user password/token/otp stripped
        post_resp = self.client.post(reverse('admin_backup_download'))
        self.assertEqual(post_resp.status_code, 200)
        payload = json.loads(post_resp.content.decode('utf-8'))
        user_records = [r for r in payload if r.get('model') == 'accounts.user']
        self.assertTrue(len(user_records) >= 2)
        for u in user_records:
            fields = u.get('fields', {})
            self.assertNotIn('password', fields)
            self.assertNotIn('activation_token', fields)
            self.assertNotIn('otp_code', fields)

    def test_inquiry_toggle_requires_post(self):
        inq = PartnershipInquiry.objects.create(
            organization_name='Acme Telecom', contact_name='Ali',
            email='ali@acme.so', message='Let us partner'
        )
        self.client.force_login(self.organizer)

        self.assertEqual(self.client.get(reverse('admin_inquiry_toggle', args=[inq.id])).status_code, 405)
        self.assertEqual(self.client.post(reverse('admin_inquiry_toggle', args=[inq.id])).status_code, 302)
        inq.refresh_from_db()
        self.assertTrue(inq.is_reviewed)

    def test_global_stats_cache_invalidates_on_model_changes(self):
        self.client.get(reverse('home'))
        cached = cache.get(GLOBAL_STATS_CACHE_KEY)
        self.assertIsNotNone(cached)
        self.assertEqual(cached['pending_apps_count'], 0)

        Application.objects.create(
            full_name='New Applicant', email='newapp@test.so',
            phone='+25263999999', current_role='Dev',
            profile_summary='Summary', status=ApplicationStatus.PENDING
        )
        # Signal must have invalidated cache
        self.assertIsNone(cache.get(GLOBAL_STATS_CACHE_KEY))

        self.client.get(reverse('home'))
        self.assertEqual(cache.get(GLOBAL_STATS_CACHE_KEY)['pending_apps_count'], 1)

    def test_corporate_partner_workflow_and_honeypot(self):
        # Bot blocked by honeypot
        self.client.post(reverse('partner_apply'), {
            'company_security_check_hp': 'bot_value',
            'company_name': 'Spam Corp',
            'website_url': 'https://spam.example',
            'chairman_name': 'Bot',
            'chairman_title': 'CEO',
            'contact_person_name': 'Bot',
            'contact_email': 'bot@spam.example',
        })
        self.assertFalse(CorporatePartner.objects.filter(company_name='Spam Corp').exists())

        # Valid submission + organizer approval
        partner = CorporatePartner.objects.create(
            company_name='Horn Cloud Ltd', website_url='https://horncloud.so',
            tier=PartnerTier.STRATEGIC, status=PartnerStatus.PENDING,
            chairman_name='Hassan Duale', chairman_title='Chairman',
            chairman_quote='Proud to support TechClub.',
            contact_person_name='Amina', contact_email='amina@horncloud.so',
            contact_phone='+25263000111'
        )
        self.client.force_login(self.organizer)
        resp = self.client.post(reverse('admin_partner_status', args=[partner.id, PartnerStatus.APPROVED]))
        self.assertEqual(resp.status_code, 302)
        partner.refresh_from_db()
        self.assertTrue(partner.is_published)

        # Invalid display_order handled gracefully without 500
        edit_resp = self.client.post(reverse('admin_partner_edit', args=[partner.id]), {
            'tier': PartnerTier.STRATEGIC,
            'display_order': 'not-a-number',
            'chairman_name': 'Hassan Duale',
            'chairman_title': 'Chairman',
            'chairman_quote': 'Updated quote',
        })
        self.assertEqual(edit_resp.status_code, 302)
