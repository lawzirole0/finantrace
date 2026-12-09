from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from accounts.models import CURRENCY_CHOICES


class SettingsViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.client.login(username='testuser', password='pass123')

    def test_settings_get(self):
        response = self.client.get(reverse('settings'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'settings/index.html')
        self.assertIn('currency_choices', response.context)

    def test_settings_post_valid_currency(self):
        response = self.client.post(reverse('settings'), {'action': 'update_currency', 'currency': 'EUR'})
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.currency, 'EUR')

    def test_settings_post_invalid_currency(self):
        response = self.client.post(reverse('settings'), {'action': 'update_currency', 'currency': 'INVALID'})
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.currency, 'NGN')

    def test_settings_all_currencies(self):
        for code, _ in CURRENCY_CHOICES:
            self.client.post(reverse('settings'), {'action': 'update_currency', 'currency': code})
            self.user.profile.refresh_from_db()
            self.assertEqual(self.user.profile.currency, code, f"Failed to set currency {code}")

    def test_settings_update_business_type(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_business_type', 'business_type': 'company_ltd',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.business_type, 'company_ltd')
        self.assertTrue(self.client.session['business_type_chosen'])

    def test_settings_update_business_type_invalid(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_business_type', 'business_type': 'not_a_type',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.business_type, 'individual_freelancer')

    def test_settings_update_language(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_language', 'language': 'pidgin',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.language, 'pidgin')

    def test_settings_update_language_invalid(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_language', 'language': 'not_a_lang',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.language, 'english')

    def test_settings_update_profession(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_profile', 'profession': 'food',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.profession, 'food')

    def test_settings_update_role(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_profile', 'role': 'client',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.role, 'client')

    def test_settings_update_profession_invalid(self):
        response = self.client.post(reverse('settings'), {
            'action': 'update_profile', 'profession': 'not_a_profession',
        })
        self.assertRedirects(response, reverse('settings'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.profession, 'freelancer')

    def test_settings_page_hides_phone_toggle(self):
        response = self.client.get(reverse('settings'))
        self.assertNotContains(response, 'show_phone')
        self.assertContains(response, 'Profession')
        self.assertContains(response, 'I\'m joining as')

    def test_settings_business_type_syncs_to_calculator(self):
        self.client.post(reverse('settings'), {
            'action': 'update_business_type', 'business_type': 'registered_business',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['biz_chosen'])
        self.assertEqual(response.context['all_taxes']['business_type_key'], 'registered_business')
