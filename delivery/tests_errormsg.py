"""Audit: every user-facing error path must produce a visible message.

The reliable way to check Django flash messages in tests is to look at the
RENDERED HTML (base.html renders {% if messages %}), so we assert each expected
error string actually appears in the followed response's content. This is the
strongest proof a human actually sees the message.
"""
from datetime import timedelta

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from delivery.models import Delivery, HireRequest, SkillListing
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


def _post_and_assert_msg(self, client, data, expected, label):
    """POST with follow; assert 200 AND the expected message text is rendered."""
    with self.subTest(scenario=label):
        resp = client.post(data['url'] if 'url' in data else '/delivery/', data=data, follow=True)
        self.assertEqual(resp.status_code, 200, f'{label}: status {resp.status_code}')
        html = resp.content.decode('utf-8', errors='ignore')
        self.assertIn(expected, html, f'{label}: message not rendered')


def _make_delivery(poster, status='open', rider=None, payment_method='escrow',
                   payment_status='none', fee='0'):
    return Delivery.objects.create(
        poster=poster,
        item_description='test package',
        pickup_area='Yaba',
        dropoff_area='Ikeja',
        pickup_state='Lagos',
        dropoff_state='Lagos',
        fee=fee,
        payment_method=payment_method,
        payment_status=payment_status,
        status=status,
        rider=rider,
        escrow_amount=fee,
    )


class ErrorMessageAuditTest(TestCase):

    def setUp(self):
        self.client_u = User.objects.create_user(username='client@x.com', email='client@x.com', password='p')
        _profile(self.client_u, 'Lagos', 'Yaba', role='client')
        self.worker_u = User.objects.create_user(username='worker@x.com', email='worker@x.com', password='p')
        _profile(self.worker_u, 'Ogun', 'Abeokuta', role='worker')
        self.outsider_u = User.objects.create_user(username='out@x.com', email='out@x.com', password='p')
        _profile(self.outsider_u, 'Rivers', 'Port Harcourt', role='both')
        self.c = Client(); self.c.login(username='client@x.com', password='p')
        self.w = Client(); self.w.login(username='worker@x.com', password='p')
        self.o = Client(); self.o.login(username='out@x.com', password='p')

    # ---------------- delivery hub: posting errors ----------------

    def test_delivery_post_errors(self):
        base = {'section': 'post_delivery', 'tab': 'post'}
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': '', 'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
             'pickup_state': 'Lagos', 'dropoff_state': 'Lagos', 'fee': '1000'},
            'Item, pickup area and dropoff area are required.', 'delivery missing item')
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': 'shoes', 'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
             'pickup_state': '', 'dropoff_state': '', 'fee': '1000'},
            'Pick the pickup and dropoff states.', 'delivery missing states')
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': 'shoes', 'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
             'pickup_state': 'Kano', 'dropoff_state': 'Lagos', 'fee': '1000', 'dropoff_address': '12 Adeola St, Ikeja'},
            'Pick an area that belongs to the pickup state.', 'delivery pickup area mismatch')
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': 'shoes', 'pickup_area': 'Yaba', 'dropoff_area': 'Kano',
             'pickup_state': 'Lagos', 'dropoff_state': 'Lagos', 'fee': '1000', 'dropoff_address': '12 Adeola St, Ikeja'},
            'Pick an area that belongs to the dropoff state.', 'delivery dropoff area mismatch')
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': 'shoes', 'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
             'pickup_state': 'Lagos', 'dropoff_state': 'Lagos', 'fee': 'abc', 'dropoff_address': '12 Adeola St, Ikeja'},
            'Enter a valid delivery fee', 'delivery invalid fee')
        _post_and_assert_msg(
            self, self.c,
            {**base, 'item_description': 'shoes', 'pickup_area': 'Yaba', 'dropoff_area': 'Ikeja',
             'pickup_state': 'Lagos', 'dropoff_state': 'Lagos', 'fee': '20000', 'payment_method': 'escrow',
             'dropoff_address': '12 Adeola St, Ikeja'},
            'You need \u20a620000 in your wallet', 'delivery escrow insufficient')

    def test_delivery_pickup_and_cancel_errors(self):
        d = _make_delivery(self.client_u)
        _post_and_assert_msg(self, self.c,
                             {'section': 'pick_up', 'delivery_id': d.id},
                             'You cannot pick up your own delivery.', 'pick own delivery')
        # worker picks it up successfully, outsider then can't
        self.w.post('/delivery/', {'section': 'pick_up', 'delivery_id': d.id}, follow=True)
        d.refresh_from_db()
        self.assertEqual(d.status, 'picked_up')
        _post_and_assert_msg(self, self.o,
                             {'section': 'pick_up', 'delivery_id': d.id},
                             'This delivery is no longer available.', 'pick taken delivery')
        # cancel by non-poster
        _post_and_assert_msg(self, self.w,
                             {'section': 'cancel', 'delivery_id': d.id},
                             'Only the poster can cancel this delivery.', 'cancel not poster')
        # delivered delivery cannot be cancelled
        w2 = self.w
        _post_and_assert_msg(self, self.w,
                             {'section': 'mark_delivered', 'delivery_id': d.id},
                             f'Delivery {d.tracking_number} delivered', 'mark delivered ok')  # noqa
        d.refresh_from_db()
        self.assertEqual(d.status, 'delivered')
        _post_and_assert_msg(self, self.c,
                             {'section': 'cancel', 'delivery_id': d.id},
                             'Only open or in-transit deliveries can be cancelled.', 'cancel delivered')
        self.assertTrue(w2)

    def test_mark_delivered_errors(self):
        d = _make_delivery(self.client_u)
        self.w.post('/delivery/', {'section': 'pick_up', 'delivery_id': d.id}, follow=True)
        _post_and_assert_msg(self, self.c,
                             {'section': 'mark_delivered', 'delivery_id': d.id},
                             'Only the rider who picked it up can mark it delivered.', 'mark not rider')
        self.w.post('/delivery/', {'section': 'mark_delivered', 'delivery_id': d.id}, follow=True)
        d.refresh_from_db()
        self.assertEqual(d.status, 'delivered')
        _post_and_assert_msg(self, self.w,
                             {'section': 'mark_delivered', 'delivery_id': d.id},
                             'This delivery is not in progress.', 'mark not in progress')

    def test_track_errors(self):
        _post_and_assert_msg(self, self.c,
                             {'section': 'track', 'tracking_number': '   '},
                             'Enter a tracking number.', 'track empty')
        _post_and_assert_msg(self, self.c,
                             {'section': 'track', 'tracking_number': 'BOGUS123'},
                             'No delivery found with code BOGUS123', 'track not found')

    def test_skill_post_errors(self):
        base = {'section': 'post_skill', 'tab': 'post'}
        _post_and_assert_msg(self, self.w,
                             {**base, 'title': '', 'area': 'Abeokuta', 'state': 'Ogun', 'charge': '5000'},
                             'A skill title and your area are required.', 'skill missing title')
        _post_and_assert_msg(self, self.w,
                             {**base, 'title': 'Tailoring', 'area': 'Abeokuta', 'state': '', 'charge': '5000'},
                             'Pick the state you work in.', 'skill missing state')
        _post_and_assert_msg(self, self.w,
                             {**base, 'title': 'Tailoring', 'area': 'Yaba', 'state': 'Ogun', 'charge': '5000'},
                             'Pick an area that belongs to the state you work in.', 'skill area mismatch')
        _post_and_assert_msg(self, self.w,
                             {**base, 'title': 'Tailoring', 'area': 'Abeokuta', 'state': 'Ogun', 'charge': 'free'},
                             'Set a fixed price', 'skill invalid charge')

    def test_hire_errors(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='5000', is_active=True)
        # hire self
        _post_and_assert_msg(self, self.w,
                             {'section': 'hire', 'listing_id': listing.id, 'item': 'kaftan'},
                             'You cannot hire yourself.', 'hire self')
        listing.is_active = False
        listing.save()
        _post_and_assert_msg(self, self.c,
                             {'section': 'hire', 'listing_id': listing.id, 'item': 'kaftan'},
                             'This listing is no longer available.', 'hire inactive')
        listing.is_active = True
        listing.save()
        _post_and_assert_msg(self, self.c,
                             {'section': 'hire', 'listing_id': listing.id, 'item': ''},
                             'Tell the worker what you need.', 'hire no item')
        _post_and_assert_msg(self, self.c,
                             {'section': 'hire', 'listing_id': listing.id, 'item': 'kaftan', 'budget': 'free'},
                             'Enter a valid budget', 'hire invalid budget')
        _post_and_assert_msg(self, self.c,
                             {'section': 'hire', 'listing_id': listing.id, 'item': 'kaftan',
                              'budget': '10000', 'payment_method': 'escrow'},
                             'You need \u20a65000.00 in your wallet', 'hire escrow insufficient')

    def test_order_flow_worker_errors(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='0', is_active=True)
        hire = HireRequest.objects.create(skill=listing, client=self.client_u, item='kaftan', status='requested')
        # start before accept -> error
        _post_and_assert_msg(self, self.w,
                             {'section': 'order_start', 'hire_id': hire.id},
                             'Only accepted orders can be started.', 'start not accepted')
        # accept
        self.w.post('/delivery/', {'section': 'order_accept', 'hire_id': hire.id}, follow=True)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'accepted')
        # accept twice -> error
        _post_and_assert_msg(self, self.w,
                             {'section': 'order_accept', 'hire_id': hire.id},
                             'This order is not awaiting your confirmation.', 'accept again')
        # start now works
        self.w.post('/delivery/', {'section': 'order_start', 'hire_id': hire.id}, follow=True)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        # complete works (no charge -> submits for platform review)
        self.w.post('/delivery/', {
            'section': 'order_complete', 'hire_id': hire.id,
            'work_report': 'Tailored the kaftan and handed it to the client as agreed.'}, follow=True)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')
        # complete again -> error
        _post_and_assert_msg(self, self.w,
                             {'section': 'order_complete', 'hire_id': hire.id},
                             'Only started or accepted orders can be submitted for review.', 'complete again')
        _post_and_assert_msg(self, self.w,
                             {'section': 'order_decline', 'hire_id': hire.id},
                             'This order is no longer awaiting your response.', 'decline after accept')

    def test_order_client_errors(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='0', is_active=True)
        hire = HireRequest.objects.create(skill=listing, client=self.client_u, item='kaftan', status='requested')
        self.c.post('/delivery/', {'section': 'order_cancel', 'hire_id': hire.id}, follow=True)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'cancelled')
        _post_and_assert_msg(self, self.c,
                             {'section': 'order_cancel', 'hire_id': hire.id},
                             'This order cannot be cancelled right now.', 'cancel cancelled')

    def test_rating_errors(self):
        d = _make_delivery(self.client_u, rider=self.worker_u, status='picked_up')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '5'},
                             'You can only rate a delivered delivery.', 'rate not delivered')
        d.status = 'delivered'
        d.save()
        _post_and_assert_msg(self, self.w,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '5'},
                             'Only the poster can rate this delivery.', 'rate not poster')
        _post_and_assert_msg(self, self.w,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '99'},
                             'Only the poster can rate this delivery.', 'rate not poster 2')  # role check first
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '99'},
                             'Pick a rating from 1 to 5 stars.', 'rate invalid stars')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '5'},
                             'Thanks! You rated the rider 5\u2605.', 'rate ok')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_rider', 'delivery_id': d.id, 'stars': '5'},
                             'You already rated this delivery.', 'rate twice')
        # rating own delivery (rider == poster)
        d2 = _make_delivery(self.worker_u, rider=self.worker_u, status='delivered')
        _post_and_assert_msg(self, self.w,
                             {'section': 'rate_rider', 'delivery_id': d2.id, 'stars': '5'},
                             'You cannot rate yourself.', 'rate self')

    def test_rate_worker_errors(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='0', is_active=True)
        hire = HireRequest.objects.create(skill=listing, client=self.client_u, item='kaftan', status='requested')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5'},
                             'You can only rate a completed job.', 'rate not completed')
        hire.status = 'completed'
        hire.save()
        resp = self.w.post('/delivery/', {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5'}, follow=True)
        self.assertEqual(resp.status_code, 404, 'rate not client: should 404 for non-client')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '0'},
                             'Pick a rating from 1 to 5 stars.', 'rate invalid stars')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5'},
                             'Thanks! You rated', 'rate ok')
        _post_and_assert_msg(self, self.c,
                             {'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5'},
                             'You already rated this job.', 'rate twice')

    def test_hire_tracking_access_error(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='0', is_active=True)
        hire = HireRequest.objects.create(skill=listing, client=self.client_u, item='kaftan', status='requested')
        resp = self.o.get(reverse('hire_tracking', kwargs={'hire_id': hire.id}), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Only the client and the worker can view this order tracking.',
                      resp.content.decode('utf-8', errors='ignore'), 'tracking access message')

    def test_location_json_errors(self):
        listing = SkillListing.objects.create(
            user=self.worker_u, category='other', title='Tailoring',
            area='Abeokuta', state='Ogun', description='', charge='0', is_active=True)
        hire = HireRequest.objects.create(skill=listing, client=self.client_u, item='kaftan', status='accepted')
        # client cannot toggle (only worker)
        r = self.c.post(f'/delivery/orders/{hire.id}/location/toggle/')
        self.assertEqual(r.status_code, 403)
        self.assertIn('Only the worker can control live location sharing.', r.json()['error'])
        # ping with sharing off
        r = self.w.post(f'/delivery/orders/{hire.id}/location/ping/', {'lat': '6.5', 'lng': '3.3'})
        self.assertEqual(r.status_code, 400)
        self.assertIn('Live location sharing is off.', r.json()['error'])
        hire.share_location = True
        hire.save()
        # bad coordinates
        r = self.w.post(f'/delivery/orders/{hire.id}/location/ping/', {'lat': 'xyz', 'lng': '3.3'})
        self.assertEqual(r.status_code, 400)
        self.assertIn('Valid lat and lng are required.', r.json()['error'])
        # non-worker ping forbidden
        r = self.c.post(f'/delivery/orders/{hire.id}/location/ping/', {'lat': '6.5', 'lng': '3.3'})
        self.assertEqual(r.status_code, 403)
        self.assertIn('Only the worker can send location pings.', r.json()['error'])
        # client poll works, non-client blocked
        r = self.w.get(f'/delivery/orders/{hire.id}/location/poll/')
        self.assertEqual(r.status_code, 403)
        self.assertIn('Only the client can view live location.', r.json()['error'])

    # ---------------- chat ----------------

    def test_chat_errors(self):
        resp = self.c.post(f'/chat/{self.client_u.id}/', {'body': 'hi'}, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn('You cannot message yourself.',
                      resp.content.decode('utf-8', errors='ignore'), 'chat self')
        _post_and_assert_msg(self, self.c,
                             {'url': f'/chat/{self.worker_u.id}/', 'body': '   '},
                             'Message cannot be empty.', 'chat empty')
        _post_and_assert_msg(self, self.c,
                             {'url': f'/chat/{self.worker_u.id}/', 'body': 'x' * 2001},
                             'Messages are limited to 2000 characters.', 'chat too long')

    # ---------------- dashboard ----------------

    def test_dashboard_errors(self):
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'quick_log': '1', 'raw_input': 'hello world'},
                             'No amount found.', 'quicklog no amount')
        task = self._task()
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'section': 'edit_task',
                              'task_id': task.id, 'title': '   '},
                             'Task title cannot be empty.', 'edit task empty')
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'section': 'log_work',
                              'description': 'did work', 'date': 'not-a-date'},
                             'Enter a valid date (YYYY-MM-DD).', 'log work bad date')
        future = (timezone.localdate() + timedelta(days=2)).isoformat()
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'section': 'log_work',
                              'description': 'did work', 'date': future},
                             'You cannot log work for a future date.', 'log work future date')
        work = self._work()
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'section': 'edit_work',
                              'log_id': work.id, 'description': '   '},
                             'Work description cannot be empty.', 'edit work empty')
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('dashboard'), 'section': 'save_strategy',
                              'target_revenue': 'abc'},
                             'Target revenue must be a number', 'strategy bad revenue')

    def _task(self):
        from business.models import Task
        return Task.objects.create(user=self.client_u, title='todo', description='', priority='medium')

    def _work(self):
        from business.models import DailyWorkLog
        return DailyWorkLog.objects.create(user=self.client_u, description='did', category='other',
                                           date=timezone.localdate())

    # ---------------- reconciliation ----------------

    def test_reconciliation_error(self):
        resp = self.c.post(reverse('trace_result'), {
            'opening': 'abc', 'deposits': '0', 'withdrawals': '0', 'closing': '0',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Please enter valid numeric values.',
                      resp.content.decode('utf-8', errors='ignore'), 'recon invalid numbers')

    # ---------------- business ----------------

    def test_business_errors(self):
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('my_business'), 'action': 'save', 'business_name': '  '},
                             'Business name is required.', 'business no name')
        resp = self.c.post(reverse('toggle_connect', kwargs={'user_id': self.client_u.id}), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn('You cannot connect with yourself.',
                      resp.content.decode('utf-8', errors='ignore'), 'connect self')

    # ---------------- payments ----------------

    def test_payments_errors(self):
        _post_and_assert_msg(self, self.c,
                             {'url': reverse('cancel_subscription')},
                             'You don&#x27;t have an active subscription to cancel.', 'cancel no sub')

    # ---------------- accounts ----------------

    def test_login_error(self):
        c = Client()
        resp = c.post(reverse('login'), {'email': 'client@x.com', 'password': 'wrong'}, follow=True)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8', errors='ignore')
        self.assertIn('Invalid email or password.', html, 'login bad password')
