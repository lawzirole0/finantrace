import re
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from django.core import mail

from delivery.models import Delivery, DeliveryTracking, HireRequest, SkillListing
from wallet.models import Wallet


def _profile(user, state, area, role='both'):
    p = user.profile
    p.state = state
    p.area = area
    p.role = role
    p.phone = '0807111000'
    p.email_verified = True
    p.save()
    return p


class HumanCrawlMixin:
    """Follow every internal link a human can click; fail on 4xx/5xx."""

    def crawl(self, client, path):
        resp = client.get(path)
        self.assertIn(resp.status_code, (200, 301, 302), f'{path} -> {resp.status_code}')
        html = resp.content.decode('utf-8', errors='ignore')
        hrefs = set(re.findall(r'href="([^"]+)"', html))
        for href in hrefs:
            if not href.startswith('/') or '#' in href or '{' in href:
                continue
            if href.startswith('/x7k2-admin'):
                continue
            r = client.get(href)
            self.assertNotEqual(r.status_code, 404, f'dead link on {path}: {href}')
            self.assertNotEqual(r.status_code, 500, f'500 on {path}: {href}')
        return resp


class HumanNavigationTest(TestCase, HumanCrawlMixin):

    def test_public_landing_crawl(self):
        self.crawl(self.client, '/')
        self.crawl(self.client, '/guide/')
        self.crawl(self.client, '/accounts/login/')
        self.crawl(self.client, '/accounts/signup/')

    def test_real_signup_verify_and_dashboard(self):
        c = Client()
        c.get('/accounts/signup/')
        s = c.session
        s['signup_started'] = timezone.now().timestamp() - 120
        s.save()
        data = {
            'email': 'human@example.com',
            'role': 'both',
            'profession': 'service',
            'currency': 'NGN',
            'phone': '0803 123 4567',
            'years_of_experience': '3',
            'bio': 'Tailor and delivery rider',
            'state': 'Ogun',
            'area': 'Abeokuta',
            'password1': 'Humanpass123!',
            'password2': 'Humanpass123!',
            'website': '',
        }
        resp = c.post('/accounts/signup/', data)
        self.assertEqual(resp.status_code, 302, resp.content[:400])
        user = User.objects.get(email='human@example.com')
        self.assertFalse(user.profile.email_verified)
        self.assertTrue(user.profile.phone, '08031234567')
        # email with verify link was "sent"
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r'http://testserver(/accounts/verify-email/\S+)', mail.outbox[0].body).group(1)
        r = c.get(link)
        self.assertEqual(r.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.profile.email_verified)
        # dashboard after signup
        self.crawl(c, '/dashboard/')

    def test_skill_order_lifecycle(self):
        ada = User.objects.create_user(username='ada@x.com', email='ada@x.com', password='p')
        _profile(ada, 'Ogun', 'Abeokuta')
        chidi = User.objects.create_user(username='chidi@x.com', email='chidi@x.com', password='p')
        _profile(chidi, 'Lagos', 'Yaba')
        Wallet.objects.create(user=chidi, balance=100000)

        ca = Client(); ca.login(username='ada@x.com', password='p')
        cc = Client(); cc.login(username='chidi@x.com', password='p')

        # worker posts a skill listing
        r = ca.post('/delivery/', {'section': 'post_skill', 'title': 'Tailor — kaftan & native outfits',
                                   'area': 'Abeokuta', 'state': 'Ogun', 'category': 'other',
                                   'description': 'Custom native wear', 'charge': '5000'}, follow=True)
        self.assertEqual(r.status_code, 200)
        listing = SkillListing.objects.get(user=ada)
        self.assertTrue(listing.is_active)

        # market shows it to the client; client hires
        r = cc.get('/delivery/')
        self.assertContains(r, 'Tailor')
        r = cc.post('/delivery/', {'section': 'hire', 'listing_id': listing.id,
                                   'item': '2 kaftans', 'details': 'Blue and green',
                                   'quantity': '2', 'budget': '12000', 'where': 'Abeokuta'}, follow=True)
        self.assertEqual(r.status_code, 200)
        hire = HireRequest.objects.get(skill=listing)
        self.assertEqual(hire.status, 'requested')

        # client sees it under Orders I Placed
        r = cc.get('/delivery/orders/')
        self.assertContains(r, 'kaftans')

        # worker sees it under Jobs For Me, accepts
        r = ca.get('/delivery/orders/')
        self.assertContains(r, 'kaftans')
        r = ca.post('/delivery/', {'section': 'order_accept', 'hire_id': hire.id}, follow=True)
        self.assertEqual(r.status_code, 200)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'accepted')

        # client notified
        r = cc.get('/dashboard/notifications/')
        self.assertContains(r, 'Order accepted')

        # worker submits a work report -> escrow stays held during platform review
        r = ca.post('/delivery/', {'section': 'order_complete', 'hire_id': hire.id,
                                   'work_report': 'Sewed the two kaftans in blue and green and delivered them.'}, follow=True)
        self.assertEqual(r.status_code, 200)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')
        self.assertEqual(hire.payment_status, 'held')

        # platform review approves -> completed, escrow released to the worker
        from delivery.reviews import approve_hire_work
        approve_hire_work(hire)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')

        # client rates worker
        r = cc.post('/delivery/', {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5'}, follow=True)
        self.assertEqual(r.status_code, 200)
        hire.refresh_from_db()
        self.assertTrue(hasattr(hire, 'rating'))

        # worker profile reflects the completed job + rating
        r = ca.get(f'/delivery/workers/{ada.id}/')
        self.assertContains(r, '5.0')
        self.assertContains(r, 'job completed')

    def test_delivery_lifecycle(self):
        chidi = User.objects.create_user(username='chidid@x.com', email='chidid@x.com', password='p')
        _profile(chidi, 'Lagos', 'Yaba')
        ada = User.objects.create_user(username='adad@x.com', email='adad@x.com', password='p')
        _profile(ada, 'Ogun', 'Abeokuta')
        Wallet.objects.create(user=chidi, balance=100000)

        cc = Client(); cc.login(username='chidid@x.com', password='p')
        ca = Client(); ca.login(username='adad@x.com', password='p')

        r = cc.post('/delivery/', {'section': 'post_delivery', 'item_description': '2 cartons of shoes',
                                   'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
                                   'pickup_state': 'Lagos', 'dropoff_state': 'Lagos',
                                   'dropoff_address': '14 Adeola Street, Ikeja',
                                   'fee': '2000'}, follow=True)
        self.assertEqual(r.status_code, 200)
        delivery = Delivery.objects.get(poster=chidi)
        self.assertEqual(delivery.status, 'open')

        # deliveries no longer surface on the market feed; rider picks up via the hub POST
        r = ca.get('/delivery/')
        self.assertNotContains(r, '2 cartons of shoes')
        r = ca.post('/delivery/', {'section': 'pick_up', 'delivery_id': delivery.id}, follow=True)
        self.assertEqual(r.status_code, 200)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'picked_up')

        # detail page shows tracking
        r = cc.get(f'/delivery/{delivery.tracking_number}/')
        self.assertEqual(r.status_code, 200)

        # rider marks delivered; poster approves; poster rates
        r = ca.post('/delivery/', {'section': 'mark_delivered', 'delivery_id': delivery.id}, follow=True)
        self.assertEqual(r.status_code, 200)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'awaiting_approval')
        r = cc.post('/delivery/', {'section': 'delivery_approve', 'delivery_id': delivery.id}, follow=True)
        self.assertEqual(r.status_code, 200)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')
        r = cc.post('/delivery/', {'section': 'rate_rider', 'delivery_id': delivery.id, 'stars': '5'}, follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(delivery.tracking_events.count(), 4)

    def test_chat_between_users(self):
        ada = User.objects.create_user(username='ada3@x.com', email='ada3@x.com', password='p')
        _profile(ada, 'Ogun', 'Abeokuta')
        chidi = User.objects.create_user(username='chidi3@x.com', email='chidi3@x.com', password='p')
        _profile(chidi, 'Lagos', 'Yaba')

        ca = Client(); ca.login(username='ada3@x.com', password='p')
        cc = Client(); cc.login(username='chidi3@x.com', password='p')

        r = ca.post(f'/chat/{chidi.id}/', {'body': 'Hello, can you deliver my shoes tomorrow?'}, follow=True)
        self.assertEqual(r.status_code, 200)
        r = ca.get('/chat/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'chidi3')
        r = cc.get('/chat/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Hello')
        r = cc.get(f'/chat/{ada.id}/')
        self.assertEqual(r.status_code, 200)

    def test_logged_in_pages_all_render(self):
        user = User.objects.create_user(username='t@x.com', email='t@x.com', password='p')
        _profile(user, 'Ogun', 'Abeokuta')
        c = Client(); c.login(username='t@x.com', password='p')
        for path in ['/dashboard/', '/delivery/', '/delivery/orders/', '/delivery/people-near/',
                     '/ideas/', '/ideas/notepad/', '/finance/', '/finance/tax-calculator/',
                     '/reconciliation/', '/business/directory/', '/settings/', '/chat/',
                     '/dashboard/notifications/', f'/delivery/workers/{user.id}/']:
            r = c.get(path)
            self.assertEqual(r.status_code, 200, f'{path} -> {r.status_code}')
        self.assertEqual(c.get('/guide/').status_code, 302, 'guide redirects logged-in users to dashboard')
        # dashboard interactions a human would do
        r = c.post('/dashboard/', {'quick_log': '1', 'raw_input': 'spent 500 on transport'}, follow=True)
        self.assertEqual(r.status_code, 200)
        r = c.post('/dashboard/', {'section': 'daily_checkin', 'mood': 'good', 'note': 'productive', 'win': 'closed 2 deals'}, follow=True)
        self.assertEqual(r.status_code, 200)
