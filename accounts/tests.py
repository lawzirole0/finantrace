from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse
from .models import UserProfile, CURRENCY_CHOICES, CURRENCY_SYMBOLS
from .context_processors import profile_context


class UserProfileModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")

    def test_profile_created_on_user_creation(self):
        self.assertTrue(hasattr(self.user, 'profile'))
        self.assertIsInstance(self.user.profile, UserProfile)

    def test_profile_default_values(self):
        profile = self.user.profile
        self.assertEqual(profile.profession, 'freelancer')
        self.assertEqual(profile.currency, 'NGN')
        self.assertEqual(profile.trial_uses_remaining, 3)
        self.assertEqual(profile.subscription_status, 'free')

    def test_trial_uses_percent(self):
        profile = self.user.profile
        self.assertEqual(profile.trial_uses_percent, 100.0)
        profile.trial_uses_remaining = 1
        self.assertAlmostEqual(profile.trial_uses_percent, 100 / 3)

    def test_country_change_derives_currency(self):
        profile = self.user.profile
        self.assertEqual(profile.currency, 'NGN')
        profile.country = 'US'
        profile.save(update_fields=['country', 'currency'])
        profile.refresh_from_db()
        self.assertEqual(profile.currency, 'USD')

    def test_country_unchanged_keeps_manual_currency(self):
        profile = self.user.profile
        profile.currency = 'EUR'
        profile.save(update_fields=['currency'])
        profile.save(update_fields=['bio'])
        profile.refresh_from_db()
        self.assertEqual(profile.currency, 'EUR')

    def test_currency_follows_country_uk(self):
        profile = self.user.profile
        profile.country = 'GB'
        profile.save(update_fields=['country', 'currency'])
        profile.refresh_from_db()
        self.assertEqual(profile.currency, 'GBP')

    def test_profile_str(self):
        self.assertEqual(str(self.user.profile), "testuser - freelancer")


class LoginSignupViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="pass123")

    def test_login_get(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_signup_get(self):
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)

    def test_logout(self):
        self.client.login(username='testuser', password='pass123')
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('landing'))

    def test_login_post_valid(self):
        response = self.client.post(reverse('login'), {'email': 'test@example.com', 'password': 'pass123'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_post_invalid(self):
        response = self.client.post(reverse('login'), {'email': 'test@example.com', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)

    def test_signup_post_valid(self):
        response = self.client.post(reverse('signup'), {
            'email': 'new@example.com',
            'role': 'both',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '08031234567',
            'years_of_experience': '5',
            'bio': 'Kaftan tailor in Lagos.',
            'state': 'Lagos',
            'area': 'Yaba',
            'password1': 'securepass123',
            'password2': 'securepass123',
        })
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(email='new@example.com')
        self.assertEqual(user.profile.phone, '08031234567')
        self.assertEqual(user.profile.role, 'both')
        self.assertEqual(user.profile.years_of_experience, 5)
        self.assertEqual(user.profile.bio, 'Kaftan tailor in Lagos.')
        self.assertEqual(user.profile.state, 'Lagos')
        self.assertEqual(user.profile.area, 'Yaba')

    def test_signup_post_requires_phone(self):
        response = self.client.post(reverse('signup'), {
            'email': 'new@example.com',
            'role': 'worker',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '',
            'password1': 'securepass123',
            'password2': 'securepass123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_signup_rejects_area_not_in_state(self):
        response = self.client.post(reverse('signup'), {
            'email': 'new@example.com',
            'role': 'worker',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '08031234567',
            'state': 'Lagos',
            'area': 'Kano',
            'password1': 'securepass123',
            'password2': 'securepass123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_signup_wizard_renders_steps(self):
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-step="1"')
        self.assertContains(response, 'data-step="3"')
        self.assertContains(response, 'wz-progress')
        self.assertContains(response, 'name="role"')
        self.assertContains(response, 'name="phone"')

    def test_signup_post_password_mismatch(self):
        response = self.client.post(reverse('signup'), {
            'email': 'new@example.com',
            'role': 'worker',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '08031234567',
            'password1': 'securepass123',
            'password2': 'mismatch',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())


class SignupBotProtectionTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.client = Client()
        self.valid = {
            'email': 'new@example.com',
            'role': 'both',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '08031234567',
            'years_of_experience': '5',
            'bio': 'Kaftan tailor in Lagos.',
            'state': 'Lagos',
            'area': 'Yaba',
            'password1': 'securepass123',
            'password2': 'securepass123',
        }

    def test_honeypot_field_rendered(self):
        response = self.client.get(reverse('signup'))
        self.assertContains(response, 'name="website"')

    def test_honeypot_filled_rejects_signup(self):
        data = dict(self.valid)
        data['website'] = 'http://spam.example.com'
        response = self.client.post(reverse('signup'), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_too_fast_signup_rejected(self):
        self.client.get(reverse('signup'))
        response = self.client.post(reverse('signup'), self.valid)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())
        self.assertContains(response, 'take a moment')

    def test_state_required(self):
        data = dict(self.valid)
        data['state'] = ''
        data['area'] = ''
        response = self.client.post(reverse('signup'), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_area_required(self):
        data = dict(self.valid)
        data['area'] = ''
        response = self.client.post(reverse('signup'), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_invalid_phone_rejected(self):
        data = dict(self.valid)
        data['phone'] = '0803'
        response = self.client.post(reverse('signup'), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())

    def test_signup_rate_limit_blocks(self):
        for i in range(5):
            response = self.client.post(reverse('signup'), {'email': f'spam{i}@example.com', 'role': 'both'})
            self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('signup'), self.valid)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new@example.com').exists())
        self.assertContains(response, 'Too many signups')


class EmailVerificationTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.client = Client()
        self.user = User.objects.create_user(username="verify@test.com", email="verify@test.com", password="pass123")
        self.user.profile.email_verified = False
        self.user.profile.save(update_fields=['email_verified'])

    def _token(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        return uidb64, token

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_signup_sends_verification_email(self):
        response = self.client.post(reverse('signup'), {
            'email': 'fresh@example.com',
            'role': 'both',
            'profession': 'freelancer',
            'currency': 'NGN',
            'phone': '08031234567',
            'years_of_experience': '5',
            'bio': 'Verification signup test.',
            'state': 'Lagos',
            'area': 'Yaba',
            'password1': 'securepass123',
            'password2': 'securepass123',
        })
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('verify', mail.outbox[0].subject.lower())
        self.assertIn('verify-email', mail.outbox[0].body)
        user = User.objects.get(email='fresh@example.com')
        self.assertFalse(user.profile.email_verified)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_verify_email_marks_verified(self):
        uidb64, token = self._token()
        response = self.client.get(reverse('verify_email', kwargs={'uidb64': uidb64, 'token': token}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Email verified')
        self.user.profile.refresh_from_db()
        self.assertTrue(self.user.profile.email_verified)

    def test_verify_email_invalid_token(self):
        uidb64, _ = self._token()
        response = self.client.get(reverse('verify_email', kwargs={'uidb64': uidb64, 'token': 'bogus-token'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'invalid or expired')
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.email_verified)

    def test_verify_email_unknown_user(self):
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        response = self.client.get(reverse('verify_email', kwargs={
            'uidb64': urlsafe_base64_encode(force_bytes(999999)),
            'token': 'whatever',
        }))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'invalid or expired')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_resend_verification_email(self):
        self.client.login(username='verify@test.com', password='pass123')
        response = self.client.post(reverse('resend_verification'))
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('verify', mail.outbox[0].subject.lower())

    def test_resend_verification_when_verified(self):
        self.user.profile.email_verified = True
        self.user.profile.save(update_fields=['email_verified'])
        self.client.login(username='verify@test.com', password='pass123')
        response = self.client.post(reverse('resend_verification'))
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(len(mail.outbox), 0)

    def test_dashboard_banner_for_unverified(self):
        self.client.login(username='verify@test.com', password='pass123')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Verify your email')


class ContextProcessorTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="pass123")

    def test_anonymous_user(self):
        result = profile_context(type('req', (), {'user': type('u', (), {'is_authenticated': False})()})())
        self.assertEqual(result['currency_code'], 'NGN')
        self.assertEqual(result['currency_symbol'], '₦')

    def test_authenticated_user(self):
        self.client.login(username='testuser', password='pass123')
        request = type('req', (), {'user': self.user, 'method': 'GET'})()
        result = profile_context(request)
        self.assertEqual(result['currency_code'], 'NGN')


class CurrencyTagsTest(TestCase):
    def test_currency_filter_integer(self):
        from django.template import Template, Context
        t = Template("{% load currency_tags %}{{ 5000|currency:'USD' }}")
        rendered = t.render(Context({}))
        self.assertEqual(rendered, "$5,000.00")

    def test_currency_filter_decimal(self):
        from django.template import Template, Context
        t = Template("{% load currency_tags %}{{ 1234.56|currency:'EUR' }}")
        rendered = t.render(Context({}))
        self.assertEqual(rendered, "€1,234.56")

    def test_currency_filter_zero(self):
        from django.template import Template, Context
        t = Template("{% load currency_tags %}{{ 0|currency:'USD' }}")
        rendered = t.render(Context({}))
        self.assertEqual(rendered, "$0.00")

    def test_curr_symbol_filter(self):
        from django.template import Template, Context
        t = Template("{% load currency_tags %}{{ 'JPY'|curr_symbol }}")
        rendered = t.render(Context({}))
        self.assertEqual(rendered, "¥")

    def test_curr_symbol_unknown(self):
        from django.template import Template, Context
        t = Template("{% load currency_tags %}{{ 'XXX'|curr_symbol }}")
        rendered = t.render(Context({}))
        self.assertEqual(rendered, "\u20a6")


class CURRENCY_SYMBOLS_Test(TestCase):
    def test_all_currencies_have_symbols(self):
        for code, _ in CURRENCY_CHOICES:
            self.assertIn(code, CURRENCY_SYMBOLS, f"Missing symbol for {code}")
            self.assertTrue(CURRENCY_SYMBOLS[code], f"Empty symbol for {code}")


class PasswordChangeFlowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="changer", email="changer@test.com", password="oldpass123")

    def test_password_change_requires_login(self):
        response = self.client.get(reverse('password_change'))
        self.assertEqual(response.status_code, 302)

    def test_password_change_form_renders(self):
        self.client.login(username='changer', password='oldpass123')
        response = self.client.get(reverse('password_change'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Current password')

    def test_password_change_success(self):
        self.client.login(username='changer', password='oldpass123')
        response = self.client.post(reverse('password_change'), {
            'old_password': 'oldpass123',
            'new_password1': 'NewStrongPass1!',
            'new_password2': 'NewStrongPass1!',
        })
        self.assertRedirects(response, reverse('password_change_done'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewStrongPass1!'))

    def test_password_change_wrong_old_password(self):
        self.client.login(username='changer', password='oldpass123')
        response = self.client.post(reverse('password_change'), {
            'old_password': 'wrongpass',
            'new_password1': 'NewStrongPass1!',
            'new_password2': 'NewStrongPass1!',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('oldpass123'))

    def test_topbar_links_to_password_change(self):
        self.client.login(username='changer', password='oldpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, reverse('password_change'))


class PasswordResetFlowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="resetuser", email="reset@test.com", password="oldpass123"
        )

    def test_password_reset_form_renders_unauthenticated(self):
        resp = self.client.get(reverse('password_reset'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'email')

    def test_password_reset_form_renders_authenticated(self):
        self.client.login(username='resetuser', password='oldpass123')
        resp = self.client.get(reverse('password_reset'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'email')

    def test_password_reset_done_renders(self):
        resp = self.client.get(reverse('password_reset_done'))
        self.assertEqual(resp.status_code, 200)

    def test_password_reset_complete_renders(self):
        resp = self.client.get(reverse('password_reset_complete'))
        self.assertEqual(resp.status_code, 200)

    def test_full_password_reset_flow(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes

        resp = self.client.post(reverse('password_reset'), {'email': 'reset@test.com'})
        self.assertRedirects(resp, reverse('password_reset_done'))

        self.user.refresh_from_db()
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)

        resp = self.client.get(reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token}))
        if resp.status_code == 302:
            resp = self.client.get(resp.url)
        self.assertEqual(resp.status_code, 200)

        resp = self.client.post(reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token}), {
            'new_password1': 'NewStrongPass1!',
            'new_password2': 'NewStrongPass1!',
        })
        if resp.status_code == 302 and 'set-password' in resp.url:
            resp = self.client.post(resp.url, {
                'new_password1': 'NewStrongPass1!',
                'new_password2': 'NewStrongPass1!',
            })
        self.assertEqual(resp.status_code, 302)
        self.assertIn('password-reset-complete', resp.url)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewStrongPass1!'))
        self.assertFalse(self.user.check_password('oldpass123'))

    def test_logout_redirects_to_landing(self):
        self.client.login(username='resetuser', password='oldpass123')
        resp = self.client.post(reverse('logout'))
        self.assertRedirects(resp, reverse('landing'))

    def test_logout_get_redirects_to_dashboard(self):
        self.client.login(username='resetuser', password='oldpass123')
        resp = self.client.get(reverse('logout'))
        self.assertRedirects(resp, reverse('dashboard'))
