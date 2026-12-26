from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User, UserRole, InAppNotification
from members.models import MemberProfile, Skill


class MembersPrivacyAndProfileTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.organizer = User.objects.create_user(
            username='org_members', email='org@techclub.so', password='StrongPassword123!',
            role=UserRole.ORGANIZER, is_staff=True
        )
        self.member_user = User.objects.create_user(
            username='member_pub', email='pub@techclub.so', password='StrongPassword123!',
            role=UserRole.MEMBER
        )
        self.members_only_user = User.objects.create_user(
            username='member_only', email='only@techclub.so', password='StrongPassword123!',
            role=UserRole.MEMBER
        )
        self.private_user = User.objects.create_user(
            username='member_priv', email='priv@techclub.so', password='StrongPassword123!',
            role=UserRole.MEMBER
        )

        self.pub_profile = MemberProfile.objects.create(
            user=self.member_user, full_name='Public Builder', profile_visibility='PUBLIC'
        )
        self.members_only_profile = MemberProfile.objects.create(
            user=self.members_only_user, full_name='Members Only Builder', profile_visibility='MEMBERS_ONLY'
        )
        self.priv_profile = MemberProfile.objects.create(
            user=self.private_user, full_name='Private Builder', profile_visibility='PRIVATE'
        )

    def test_directory_enforces_members_only_and_private_visibility(self):
        # Anonymous visitor sees ONLY PUBLIC profiles
        anon_resp = self.client.get(reverse('member_directory'))
        self.assertEqual(anon_resp.status_code, 200)
        self.assertContains(anon_resp, 'Public Builder')
        self.assertNotContains(anon_resp, 'Members Only Builder')
        self.assertNotContains(anon_resp, 'Private Builder')

        # Anonymous visitor hitting MEMBERS_ONLY profile directly is redirected to login
        mo_resp = self.client.get(reverse('member_profile', args=[self.members_only_profile.id]))
        self.assertEqual(mo_resp.status_code, 302)
        self.assertIn('login', mo_resp.url)

        # Anonymous visitor hitting PRIVATE profile gets 404
        priv_resp = self.client.get(reverse('member_profile', args=[self.priv_profile.id]))
        self.assertEqual(priv_resp.status_code, 404)

        # Logged-in community member sees PUBLIC and MEMBERS_ONLY, but not PRIVATE
        self.client.force_login(self.member_user)
        mem_resp = self.client.get(reverse('member_directory'))
        self.assertContains(mem_resp, 'Public Builder')
        self.assertContains(mem_resp, 'Members Only Builder')
        self.assertNotContains(mem_resp, 'Private Builder')

        mo_ok = self.client.get(reverse('member_profile', args=[self.members_only_profile.id]))
        self.assertEqual(mo_ok.status_code, 200)

    def test_profile_edit_clears_skills_and_sets_valid_notification_link(self):
        py_skill = Skill.objects.create(name='Python')
        self.pub_profile.skills.add(py_skill)
        self.client.force_login(self.member_user)

        resp = self.client.post(reverse('profile_edit'), {
            'full_name': 'Updated Builder',
            'professional_title': 'Lead Engineer',
            'organization': 'TechClub',
            'discipline': 'Software Engineering',
            'experience_level': 'Senior (5-8y)',
            'location': 'Hargeisa',
            'bio': 'Updated bio',
            'profile_visibility': 'PUBLIC',
            'skills_input': '',
        })
        self.assertEqual(resp.status_code, 302)
        self.pub_profile.refresh_from_db()
        self.assertEqual(self.pub_profile.full_name, 'Updated Builder')
        self.assertEqual(self.pub_profile.skills.count(), 0)

        notif = InAppNotification.objects.filter(recipient=self.member_user).first()
        self.assertEqual(notif.link, f'/directory/{self.pub_profile.id}/')

    def test_members_csv_export_sanitizes_formulas(self):
        self.pub_profile.full_name = '+HYPERLINK("http://evil")'
        self.pub_profile.save()
        self.client.force_login(self.organizer)
        resp = self.client.get(reverse('admin_export_members_csv'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("'+HYPERLINK", resp.content.decode('utf-8'))
