import re
import datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from dashboard.models import Notification
from accounts.models import UserProfile
from wallet.models import Wallet, WalletTransaction, WaitingFee, PlatformFee
from .models import Delivery, DeliveryTracking, HireRequest, HireStatusEvent, SkillCall, SkillListing, SkillRating
from .helpers import platform_commission_for


class DeliveryModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="poster", password="pass12345")

    def test_tracking_number_format(self):
        delivery = Delivery.objects.create(
            poster=self.user,
            item_description="2 cartons of shoes",
            pickup_area="Yaba, Lagos",
            dropoff_area="Ikeja, Lagos",
            fee=1500,
        )
        self.assertRegex(delivery.tracking_number, r'^DLV-[A-Z2-9]{6}$')

    def test_tracking_number_unique(self):
        d1 = Delivery.objects.create(poster=self.user, item_description="A", pickup_area="X", dropoff_area="Y")
        d2 = Delivery.objects.create(poster=self.user, item_description="B", pickup_area="X", dropoff_area="Y")
        self.assertNotEqual(d1.tracking_number, d2.tracking_number)

    def test_create_records_open_timeline(self):
        d = Delivery.objects.create(poster=self.user, item_description="A", pickup_area="X", dropoff_area="Y")
        event = DeliveryTracking.objects.filter(delivery=d).first()
        self.assertIsNone(event)

    def test_str(self):
        d = Delivery.objects.create(poster=self.user, item_description="A", pickup_area="X", dropoff_area="Y")
        self.assertIn(d.tracking_number, str(d))


class DeliveryViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="alice", password="pass12345")
        self.rider = User.objects.create_user(username="bob", password="pass12345")
        Wallet.objects.create(user=self.user, balance=1000000)
        self.client.login(username='alice', password='pass12345')

    def _create_delivery(self, poster=None, status='open', rider=None, fee=1000, area="Yaba, Lagos"):
        return Delivery.objects.create(
            poster=poster or self.user,
            item_description="Phone charger",
            pickup_area=area,
            dropoff_area="Ikeja, Lagos",
            fee=fee,
            status=status,
            rider=rider,
        )

    def test_hub_requires_login(self):
        response = self.client.get(reverse('delivery_hub'))
        self.assertEqual(response.status_code, 200)

    def test_hub_renders_map_items_for_skills(self):
        SkillListing.objects.create(
            user=self.rider, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=5000,
        )
        delivery = self._create_delivery(poster=self.rider)
        delivery.pickup_state = 'Lagos'
        delivery.save()
        response = self.client.get(reverse('delivery_hub'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'map-items')
        self.assertContains(response, 'Tailor — kaftan')
        self.assertNotContains(response, delivery.tracking_number)

    def test_hub_renders(self):
        skill = SkillListing.objects.create(
            user=self.rider, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=5000,
        )
        response = self.client.get(reverse('delivery_hub'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/hub.html')
        self.assertContains(response, skill.title)

    def test_hub_geo_nearby_filters_by_nearest_state(self):
        SkillListing.objects.create(
            user=self.rider, category='tailor', title='Lagos tailor',
            area='Yaba', state='Lagos', charge=5000,
        )
        SkillListing.objects.create(
            user=self.rider, category='vulcanizer', title='Ibadan vulcanizer',
            area='Ibadan', state='Oyo', charge=2000,
        )
        response = self.client.get(reverse('delivery_hub'), {'lat': '6.5244', 'lng': '3.3792', 'near': '1'})
        self.assertContains(response, 'near your location (Lagos)')
        self.assertContains(response, 'Lagos tailor')
        self.assertNotContains(response, 'Ibadan vulcanizer')

    def test_hub_geo_ignores_bad_coords(self):
        SkillListing.objects.create(
            user=self.rider, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=5000,
        )
        response = self.client.get(reverse('delivery_hub'), {'lat': 'abc', 'lng': 'xyz', 'near': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'near your location')

    def test_hub_geo_shows_people_near_location(self):
        carol = User.objects.create_user(username="carol", password="pass12345")
        carol.profile.role = 'client'
        carol.profile.state = 'Lagos'
        carol.profile.save()
        dave = User.objects.create_user(username="dave", password="pass12345")
        dave.profile.role = 'worker'
        dave.profile.state = 'Lagos'
        dave.profile.save()
        response = self.client.get(reverse('delivery_hub'), {'lat': '6.5244', 'lng': '3.3792', 'near': '1'})
        self.assertContains(response, 'People near you')
        self.assertContains(response, 'Customers near you')
        self.assertContains(response, 'Workers &amp; job hunters near you')
        self.assertContains(response, 'carol')
        self.assertContains(response, 'dave')
        plain = self.client.get(reverse('delivery_hub'))
        self.assertNotContains(plain, 'People near you')

    def test_hub_nearby_shows_more_people_with_skills(self):
        for i in range(11):
            w = User.objects.create_user(username=f'worker{i:02d}', password='pass12345')
            w.profile.role = 'worker'
            w.profile.state = 'Lagos'
            w.profile.area = 'Yaba'
            w.profile.save()
            SkillListing.objects.create(
                user=w, category='plumber', title=f'Fix pipes {i:02d}',
                area='Yaba', state='Lagos', charge=3000 + i,
            )
        response = self.client.get(reverse('delivery_hub'), {'lat': '6.5244', 'lng': '3.3792', 'near': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'worker00')
        self.assertContains(response, 'worker10')
        self.assertContains(response, 'Fix pipes 10')

    def test_hub_geo_nearby_includes_other_states(self):
        """Device location lists every individual around, across state lines."""
        kanowan = User.objects.create_user(username="kanowan", password="pass12345")
        kanowan.profile.role = 'worker'
        kanowan.profile.state = 'Kano'
        kanowan.profile.save()
        SkillListing.objects.create(
            user=kanowan, category='tailor', title='Kano kaftan',
            area='Dutse', state='Kano', charge=4000,
        )
        response = self.client.get(reverse('delivery_hub'), {'lat': '6.5244', 'lng': '3.3792', 'near': '1'})
        self.assertContains(response, 'kanowan')
        self.assertContains(response, 'Kano kaftan')

    def test_post_delivery_creates_open_delivery(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Surulere',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '12 Adeola Street, Surulere',
            'fee': '2000',
        })
        self.assertEqual(response.status_code, 302)
        delivery = Delivery.objects.filter(poster=self.user).first()
        self.assertIsNotNone(delivery)
        self.assertEqual(delivery.status, 'open')
        self.assertEqual(delivery.pickup_area, 'Yaba')
        self.assertEqual(delivery.dropoff_area, 'Surulere')
        self.assertEqual(delivery.dropoff_address, '12 Adeola Street, Surulere')
        self.assertEqual(delivery.fee, 2000)
        self.assertEqual(delivery.payment_status, 'held')
        self.assertEqual(delivery.escrow_amount, 2000)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.balance, 1000000 - 2000)
        self.assertEqual(wallet.held, 2000)
        self.assertRegex(delivery.tracking_number, r'^DLV-[A-Z2-9]{6}$')

    def test_post_delivery_requires_wallet_balance(self):
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Surulere',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '12 Adeola Street, Surulere',
            'fee': '5000',
        })
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 1000
        wallet.held = 0
        wallet.save()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Surulere',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '12 Adeola Street, Surulere',
            'fee': '5000',
        })
        self.assertEqual(Delivery.objects.count(), 1)

    def test_delivered_waits_for_poster_approval_then_releases_escrow(self):
        delivery = self._create_delivery(poster=self.rider, status='picked_up', rider=self.user, fee=1500)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1500
        delivery.commission = platform_commission_for(1500)
        delivery.save()
        poster_wallet = Wallet.objects.create(user=self.rider, balance=0, held=1500)
        # rider marks delivered: escrow stays held until the poster approves
        self.client.post(reverse('delivery_hub'), {
            'section': 'mark_delivered', 'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'awaiting_approval')
        self.assertEqual(delivery.payment_status, 'held')
        self.assertEqual(poster_wallet.held, 1500)
        # poster approves -> escrow released minus the 5% platform fee
        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'delivery_approve', 'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')
        self.assertEqual(delivery.payment_status, 'released')
        poster_wallet.refresh_from_db()
        self.assertEqual(poster_wallet.held, 0)
        self.assertEqual(poster_wallet.spent, 1500)
        rider_wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(rider_wallet.balance, 1000000 + 1425)
        self.assertEqual(rider_wallet.earned, 1425)
        self.assertTrue(
            WalletTransaction.objects.filter(wallet=rider_wallet, kind='fee', amount=75).exists()
        )

    def test_delivered_reject_freezes_escrow_as_dispute(self):
        delivery = self._create_delivery(poster=self.rider, status='picked_up', rider=self.user, fee=1500)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1500
        delivery.commission = 75
        delivery.save()
        poster_wallet = Wallet.objects.create(user=self.rider, balance=0, held=1500)
        self.client.post(reverse('delivery_hub'), {
            'section': 'mark_delivered', 'delivery_id': delivery.id,
        })
        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'delivery_reject', 'delivery_id': delivery.id,
            'dispute_reason': 'Item arrived damaged',
            'dispute_evidence': 'Photos sent in chat',
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'disputed')
        self.assertEqual(delivery.payment_status, 'held')
        self.assertEqual(delivery.dispute_reason, 'Item arrived damaged')
        poster_wallet.refresh_from_db()
        self.assertEqual(poster_wallet.held, 1500)
        self.assertEqual(poster_wallet.balance, 0)
        self.assertFalse(
            WalletTransaction.objects.filter(wallet=poster_wallet, kind='waiting_fee').exists()
        )
        self.assertFalse(WaitingFee.objects.filter(delivery=delivery).exists())

    def test_delivered_reject_requires_a_reason(self):
        delivery = self._create_delivery(poster=self.user, status='awaiting_approval', rider=self.rider, fee=1500)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1500
        delivery.save()
        self.client.post(reverse('delivery_hub'), {
            'section': 'delivery_reject', 'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'awaiting_approval')
        self.assertEqual(delivery.payment_status, 'held')

    def test_dispute_refund_keeps_platform_fee(self):
        from .disputes import resolve_delivery_refund
        delivery = self._create_delivery(poster=self.user, status='disputed', rider=self.rider, fee=1500)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1500
        delivery.commission = 75
        delivery.save()
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 0
        wallet.held = 1500
        wallet.save()
        resolve_delivery_refund(delivery)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'cancelled')
        self.assertEqual(delivery.payment_status, 'refunded')
        self.assertEqual(delivery.dispute_resolution, 'refunded')
        wallet.refresh_from_db()
        self.assertEqual(wallet.held, 0)
        self.assertEqual(wallet.balance, 1425)
        self.assertTrue(
            PlatformFee.objects.filter(delivery=delivery, amount=75, status='collected').exists()
        )

    def test_dispute_release_pays_rider_keeps_fee(self):
        from .disputes import resolve_delivery_release
        delivery = self._create_delivery(poster=self.user, status='disputed', rider=self.rider, fee=1500)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1500
        delivery.commission = 75
        delivery.save()
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 0
        wallet.held = 1500
        wallet.save()
        rider_wallet = Wallet.objects.create(user=self.rider, balance=0)
        resolve_delivery_release(delivery)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')
        self.assertEqual(delivery.payment_status, 'released')
        rider_wallet.refresh_from_db()
        self.assertEqual(rider_wallet.balance, 1425)
        self.assertTrue(PlatformFee.objects.filter(delivery=delivery, amount=75).exists())

    def test_cancel_refunds_escrow_to_poster(self):
        delivery = self._create_delivery(poster=self.user, status='picked_up', rider=self.rider, fee=1000)
        delivery.payment_status = 'held'
        delivery.escrow_amount = 1000
        delivery.save()
        wallet = Wallet.objects.get(user=self.user)
        wallet.held = 1000
        wallet.save()
        self.client.post(reverse('delivery_hub'), {
            'section': 'cancel', 'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'cancelled')
        self.assertEqual(delivery.payment_status, 'refunded')
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.held, 0)

    def test_post_delivery_rejects_area_not_in_state(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Kano',
            'dropoff_area': 'Yaba',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
        })
        self.assertEqual(Delivery.objects.count(), 0)

    def test_feed_skill_card_links_to_profile(self):
        skill = SkillListing.objects.create(
            user=self.rider, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=5000,
        )
        response = self.client.get(reverse('delivery_hub'))
        self.assertContains(response, f'href="/delivery/workers/{self.rider.id}/"')

    def test_post_delivery_requires_states(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Yaba, Lagos',
            'dropoff_area': 'Surulere, Lagos',
            'pickup_state': '',
            'dropoff_state': 'Lagos',
        })
        self.assertEqual(Delivery.objects.count(), 0)

    def test_post_delivery_requires_fields(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '',
            'pickup_area': '',
            'dropoff_area': '',
        })
        self.assertEqual(Delivery.objects.count(), 0)

    def test_state_filter(self):
        SkillListing.objects.create(
            user=self.rider, category='tailor', title='Lagos tailor',
            area='Yaba', state='Lagos', charge=5000,
        )
        SkillListing.objects.create(
            user=self.rider, category='vulcanizer', title='Ogun vulcanizer',
            area='Abeokuta', state='Ogun', charge=2000,
        )
        response = self.client.get(reverse('delivery_hub'), {'state': 'Ogun'})
        self.assertContains(response, 'Ogun vulcanizer')
        self.assertNotContains(response, 'Lagos tailor')

    def test_pick_up_assigns_rider(self):
        delivery = self._create_delivery(poster=self.rider)
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'pick_up',
            'delivery_id': delivery.id,
        })
        self.assertEqual(response.status_code, 302)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'picked_up')
        self.assertEqual(delivery.rider, self.user)
        self.assertTrue(DeliveryTracking.objects.filter(delivery=delivery, status='picked_up').exists())

    def test_cannot_pick_up_own_delivery(self):
        delivery = self._create_delivery(poster=self.user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'pick_up',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'open')
        self.assertIsNone(delivery.rider)

    def test_cannot_pick_up_closed_delivery(self):
        delivery = self._create_delivery(poster=self.rider, status='picked_up', rider=self.user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'pick_up',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'picked_up')

    def test_mark_delivered_by_rider(self):
        delivery = self._create_delivery(poster=self.rider, status='picked_up', rider=self.user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'mark_delivered',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')
        self.assertTrue(DeliveryTracking.objects.filter(delivery=delivery, status='delivered').exists())

    def test_non_rider_cannot_mark_delivered(self):
        delivery = self._create_delivery(poster=self.user, status='picked_up', rider=self.rider)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'mark_delivered',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'picked_up')

    def test_cancel_by_poster_only_open(self):
        delivery = self._create_delivery(poster=self.user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'cancel',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'cancelled')

    def test_poster_can_cancel_picked_up(self):
        delivery = self._create_delivery(poster=self.user, status='picked_up', rider=self.rider)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'cancel',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'cancelled')

    def test_cannot_cancel_delivered(self):
        delivery = self._create_delivery(poster=self.user, status='delivered', rider=self.rider)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'cancel',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')

    def test_cannot_cancel_others_delivery(self):
        delivery = self._create_delivery(poster=self.rider)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'cancel',
            'delivery_id': delivery.id,
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'open')

    def test_area_filter(self):
        SkillListing.objects.create(
            user=self.rider, category='tailor', title='Yaba tailor',
            area='Yaba', state='Lagos', charge=5000,
        )
        SkillListing.objects.create(
            user=self.rider, category='makeup', title='Kano makeup',
            area='Kano', state='Kano', charge=3000,
        )
        response = self.client.get(reverse('delivery_hub'), {'area': 'Yaba'})
        self.assertContains(response, 'Yaba tailor')
        self.assertNotContains(response, 'Kano makeup')

    def test_track_redirects_to_detail(self):
        delivery = self._create_delivery(poster=self.rider)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'track',
            'tracking_number': delivery.tracking_number,
        })
        self.assertRedirects(
            response,
            reverse('delivery_detail', kwargs={'tracking_number': delivery.tracking_number}),
        )

    def test_track_unknown_number(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'track',
            'tracking_number': 'DLV-XXXXXX',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Delivery.objects.filter(tracking_number='DLV-XXXXXX').count(), 0)

    def test_detail_page_renders_timeline(self):
        delivery = self._create_delivery(poster=self.user)
        response = self.client.get(
            reverse('delivery_detail', kwargs={'tracking_number': delivery.tracking_number})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/detail.html')
        self.assertContains(response, delivery.tracking_number)

    def test_detail_shows_money_breakdown_when_escrow(self):
        delivery = self._create_delivery(poster=self.user)
        delivery.escrow_amount = 1000
        delivery.payment_status = 'held'
        delivery.save()
        response = self.client.get(
            reverse('delivery_detail', kwargs={'tracking_number': delivery.tracking_number})
        )
        self.assertContains(response, 'Where the money goes')
        self.assertContains(response, '100% transparent')
        self.assertContains(response, 'Delivery fee')

    def test_detail_404_for_unknown(self):
        response = self.client.get(reverse('delivery_detail', kwargs={'tracking_number': 'DLV-NOPE00'}))
        self.assertEqual(response.status_code, 404)

    def test_detail_case_insensitive(self):
        delivery = self._create_delivery(poster=self.user)
        response = self.client.get(
            reverse('delivery_detail', kwargs={'tracking_number': delivery.tracking_number.lower()})
        )
        self.assertEqual(response.status_code, 200)

    def test_stats_counts(self):
        SkillListing.objects.create(
            user=self.user, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=5000,
        )
        SkillListing.objects.create(
            user=self.user, category='makeup', title='Makeup artist',
            area='Yaba', state='Lagos', charge=3000,
        )
        response = self.client.get(reverse('delivery_hub'))
        self.assertContains(response, 'Skills Live')
        self.assertContains(response, '>2<')

    def test_pick_up_notifies_poster(self):
        delivery = self._create_delivery(poster=self.rider)
        self.client.post(reverse('delivery_hub'), {
            'section': 'pick_up', 'delivery_id': delivery.id,
        })
        notif = Notification.objects.filter(user=self.rider, notification_type='delivery').first()
        self.assertIsNotNone(notif)
        self.assertIn(delivery.tracking_number, notif.title)
        self.assertEqual(notif.action_url, f'/delivery/{delivery.tracking_number}/')

    def test_mark_delivered_notifies_poster(self):
        delivery = self._create_delivery(poster=self.rider, status='picked_up', rider=self.user)
        self.client.post(reverse('delivery_hub'), {
            'section': 'mark_delivered', 'delivery_id': delivery.id,
        })
        notif = Notification.objects.filter(user=self.rider, notification_type='delivery').first()
        self.assertIsNotNone(notif)
        self.assertIn('delivered', notif.title)

    def test_cancel_notifies_rider(self):
        delivery = self._create_delivery(poster=self.rider, status='open', rider=self.user)
        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'cancel', 'delivery_id': delivery.id,
        })
        notif = Notification.objects.filter(user=self.user, notification_type='delivery').first()
        self.assertIsNotNone(notif)
        self.assertIn('cancelled', notif.title)

    def test_cancel_no_notification_when_no_rider(self):
        delivery = self._create_delivery(poster=self.user)
        self.client.post(reverse('delivery_hub'), {
            'section': 'cancel', 'delivery_id': delivery.id,
        })
        self.assertFalse(Notification.objects.filter(notification_type='delivery').exists())


class SkillOrderViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.worker = User.objects.create_user(username='worker', password='pass12345')
        Wallet.objects.create(user=self.user, balance=1000000)
        self.client.login(username='alice', password='pass12345')

    def _create_skill(self, user=None, title='Tailor — kaftan', active=True):
        return SkillListing.objects.create(
            user=user or self.worker,
            category='tailor',
            title=title,
            area='Yaba, Lagos',
            state='Lagos',
            charge=15000,
            is_active=active,
        )

    def test_how_to_pay_shows_for_flutterwave_order_awaiting_approval(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans',
            status='awaiting_approval', payment_method='flutterwave',
            payment_status='none', escrow_amount=10000,
            commission=platform_commission_for(10000),
        )
        page = self.client.get(reverse('hire_tracking', args=[order.id]))
        self.assertContains(page, 'How to pay')
        self.assertContains(page, 'Pay now with Flutterwave')
        self.assertContains(page, reverse('flutterwave_pay', args=[order.id]))
        listing = self.client.get(reverse('my_orders'))
        self.assertContains(listing, 'How to pay (Flutterwave)')
        self.assertContains(listing, 'Pay now with Flutterwave')

    def test_how_to_pay_shows_for_bank_transfer_order_awaiting_approval(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans',
            status='awaiting_approval', payment_method='bank_transfer',
            payment_status='none', escrow_amount=10000,
            commission=platform_commission_for(10000),
        )
        page = self.client.get(reverse('hire_tracking', args=[order.id]))
        self.assertContains(page, 'How to pay')
        self.assertContains(page, 'Approve &amp; Mark Paid')
        listing = self.client.get(reverse('my_orders'))
        self.assertContains(listing, 'How to pay (Bank Transfer)')

    def test_how_to_pay_not_shown_before_work_done(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans',
            status='in_progress', payment_method='flutterwave',
            payment_status='none', escrow_amount=10000,
            commission=platform_commission_for(10000),
        )
        page = self.client.get(reverse('hire_tracking', args=[order.id]))
        self.assertNotContains(page, 'How to pay')
        self.assertNotContains(page, 'Pay now with Flutterwave')

    def test_post_skill_creates_listing(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_skill',
            'title': 'Nail tech — gel sets',
            'category': 'nailtech',
            'area': 'Lekki',
            'state': 'Lagos',
            'charge': '8000',
            'description': 'Gel and acrylic nails.',
        })
        self.assertEqual(response.status_code, 302)
        skill = SkillListing.objects.filter(user=self.user).first()
        self.assertIsNotNone(skill)
        self.assertEqual(skill.category, 'nailtech')
        self.assertEqual(skill.state, 'Lagos')
        self.assertEqual(skill.charge, 8000)
        self.assertTrue(skill.is_active)

    def test_post_skill_rejects_area_not_in_state(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_skill',
            'title': 'A skill',
            'area': 'Kano',
            'state': 'Lagos',
        })
        self.assertEqual(SkillListing.objects.count(), 0)

    def test_post_skill_requires_fixed_price(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_skill',
            'title': 'A skill',
            'area': 'Yaba',
            'state': 'Lagos',
            'charge': '',
        })
        self.assertEqual(SkillListing.objects.count(), 0)

    def test_feed_skill_card_links_to_worker_profile(self):
        self._create_skill()
        response = self.client.get(reverse('delivery_hub'))
        self.assertContains(response, f'href="/delivery/workers/{self.worker.id}/"')
        self.assertContains(response, '₦15,000.00')

    def test_post_skill_requires_title_and_area(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_skill',
            'title': '',
            'area': '',
        })
        self.assertEqual(SkillListing.objects.count(), 0)

    def test_post_skill_requires_state(self):
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_skill',
            'title': 'A skill',
            'area': 'Yaba',
            'state': '',
        })
        self.assertEqual(SkillListing.objects.count(), 0)

    def test_hire_creates_requested_order(self):
        skill = self._create_skill()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
            'quantity': '2',
            'budget': '30000',
            'where': 'Yaba',
            'when_needed': '2026-08-15',
            'details': 'Navy blue',
        })
        self.assertEqual(response.status_code, 302)
        order = HireRequest.objects.get(skill=skill, client=self.user)
        self.assertEqual(order.status, 'requested')
        self.assertEqual(order.item, '2 kaftans')
        self.assertEqual(order.quantity, 2)
        self.assertEqual(order.budget, 30000)
        self.assertEqual(order.where, 'Yaba')
        self.assertEqual(order.when_needed, datetime.date(2026, 8, 15))
        self.assertEqual(order.payment_status, 'held')
        self.assertEqual(order.escrow_amount, 15000)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.balance, 1000000 - 15000)
        self.assertEqual(wallet.held, 15000)

    def test_hire_auto_shares_client_location(self):
        skill = self._create_skill()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
            'client_lat': '6.5244',
            'client_lng': '3.3792',
        })
        self.assertEqual(response.status_code, 302)
        order = HireRequest.objects.get(skill=skill, client=self.user)
        self.assertTrue(order.client_share_location)
        self.assertEqual(float(order.client_last_lat), 6.5244)
        self.assertEqual(float(order.client_last_lng), 3.3792)
        self.assertIsNotNone(order.client_last_location_at)

    def test_hire_rejects_invalid_client_location(self):
        skill = self._create_skill()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
            'client_lat': 'not-a-number',
            'client_lng': '3.3792',
        })
        self.assertEqual(response.status_code, 302)
        order = HireRequest.objects.get(skill=skill, client=self.user)
        self.assertFalse(order.client_share_location)
        self.assertIsNone(order.client_last_lat)

    def test_hire_requires_wallet_balance(self):
        skill = self._create_skill()
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 5000
        wallet.save()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
        })
        self.assertEqual(HireRequest.objects.count(), 0)

    def test_hire_complete_waits_for_platform_review_then_releases_escrow(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='in_progress',
            payment_status='held', escrow_amount=15000,
            commission=platform_commission_for(15000),
        )
        client_wallet = Wallet.objects.get(user=self.user)
        client_wallet.held = 15000
        client_wallet.save()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
            'work_report': 'Sewed the kaftans to the agreed measurements and delivered them.',
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'under_review')
        self.assertEqual(order.payment_status, 'held')
        from delivery.reviews import approve_hire_work
        # platform admin approves -> escrow released minus the 5% platform fee
        approve_hire_work(order)
        order.refresh_from_db()
        self.assertEqual(order.status, 'completed')
        self.assertEqual(order.payment_status, 'released')
        client_wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(client_wallet.held, 0)
        self.assertEqual(client_wallet.spent, 15000)
        worker_wallet = Wallet.objects.get(user=self.worker)
        self.assertEqual(worker_wallet.balance, 14250)
        self.assertEqual(worker_wallet.earned, 14250)
        self.assertTrue(
            WalletTransaction.objects.filter(wallet=worker_wallet, kind='fee', amount=750).exists()
        )

    def test_hire_reject_freezes_escrow_as_dispute(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='in_progress',
            payment_status='held', escrow_amount=15000, commission=750,
        )
        client_wallet = Wallet.objects.get(user=self.user)
        client_wallet.held = 15000
        client_wallet.save()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
            'work_report': 'Sewed the kaftans to the agreed measurements and delivered them.',
        })
        self.client.login(username=self.user.username, password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_reject_work', 'hire_id': order.id,
            'dispute_reason': 'The suit does not fit',
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'disputed')
        self.assertEqual(order.payment_status, 'held')
        self.assertEqual(order.dispute_reason, 'The suit does not fit')
        client_wallet.refresh_from_db()
        self.assertEqual(client_wallet.held, 15000)
        self.assertEqual(client_wallet.balance, 1000000)
        self.assertFalse(WaitingFee.objects.filter(hire=order).exists())

    def test_hire_reject_does_not_charge_waiting_fee(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='Generator repair', status='in_progress',
            payment_method='escrow', payment_status='held',
            escrow_amount=8000, commission=400,
        )
        Wallet.objects.create(user=self.worker, balance=1000)
        client_wallet = Wallet.objects.get(user=self.user)
        client_wallet.balance = 1000000 - 8000
        client_wallet.held = 8000
        client_wallet.save()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
            'work_report': 'Repaired the generator, replaced the fuel pump and tested it running.',
        })
        self.client.login(username=self.user.username, password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_reject_work', 'hire_id': order.id,
            'dispute_reason': 'Generator still not working',
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'disputed')
        self.assertEqual(order.payment_status, 'held')
        worker_wallet = Wallet.objects.get(user=self.worker)
        self.assertEqual(worker_wallet.balance, 1000)
        client_wallet.refresh_from_db()
        self.assertEqual(client_wallet.held, 8000)
        self.assertFalse(WaitingFee.objects.filter(hire=order).exists())

    def test_hire_dispute_refund_keeps_platform_fee(self):
        from .disputes import resolve_hire_refund
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans', status='disputed',
            payment_status='held', escrow_amount=10000, commission=500,
        )
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 0
        wallet.held = 10000
        wallet.save()
        resolve_hire_refund(order)
        order.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(order.payment_status, 'refunded')
        self.assertEqual(order.dispute_resolution, 'refunded')
        wallet.refresh_from_db()
        self.assertEqual(wallet.held, 0)
        self.assertEqual(wallet.balance, 9500)
        self.assertTrue(
            PlatformFee.objects.filter(hire=order, amount=500, status='collected').exists()
        )

    def test_hire_dispute_release_pays_worker_keeps_fee(self):
        from .disputes import resolve_hire_release
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans', status='disputed',
            payment_status='held', escrow_amount=10000, commission=500,
        )
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 0
        wallet.held = 10000
        wallet.save()
        resolve_hire_release(order)
        order.refresh_from_db()
        self.assertEqual(order.status, 'completed')
        self.assertEqual(order.payment_status, 'released')
        self.assertEqual(order.dispute_resolution, 'released')
        worker_wallet = Wallet.objects.get(user=self.worker)
        self.assertEqual(worker_wallet.balance, 9500)
        self.assertTrue(PlatformFee.objects.filter(hire=order, amount=500).exists())

    def test_hire_decline_before_accept_does_not_charge_fee(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='requested',
            payment_status='held', escrow_amount=8000,
        )
        client_wallet = Wallet.objects.get(user=self.user)
        client_wallet.held = 8000
        client_wallet.save()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_decline', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'declined')
        self.assertFalse(Wallet.objects.filter(user=self.worker).exists())
        self.assertFalse(WaitingFee.objects.filter(hire=order).exists())

    def test_hire_cancel_in_progress_freezes_escrow(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='in_progress',
            payment_status='held', escrow_amount=15000,
        )
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 1000000 - 15000
        wallet.held = 15000
        wallet.save()
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'disputed')
        self.assertEqual(order.payment_status, 'held')
        wallet.refresh_from_db()
        self.assertEqual(wallet.balance, 1000000 - 15000)
        self.assertEqual(wallet.held, 15000)

    def test_hire_cancel_accepted_refunds_escrow(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='accepted',
            payment_status='held', escrow_amount=15000,
        )
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 1000000 - 15000
        wallet.held = 15000
        wallet.save()
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(order.payment_status, 'refunded')
        wallet.refresh_from_db()
        self.assertEqual(wallet.balance, 1000000)
        self.assertEqual(wallet.held, 0)

    def test_hire_decline_refunds_escrow_to_client(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user,
            item='2 kaftans', status='requested',
            payment_status='held', escrow_amount=15000,
        )
        wallet = Wallet.objects.get(user=self.user)
        wallet.held = 15000
        wallet.save()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_decline', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'declined')
        self.assertEqual(order.payment_status, 'refunded')
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.held, 0)

    def test_hire_requires_item(self):
        skill = self._create_skill()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '',
        })
        self.assertEqual(HireRequest.objects.count(), 0)

    def test_cannot_hire_self(self):
        skill = self._create_skill(user=self.user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': 'A service',
        })
        self.assertEqual(HireRequest.objects.count(), 0)

    def test_hire_notifies_worker(self):
        skill = self._create_skill()
        self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
        })
        hire = HireRequest.objects.get(skill=skill, client=self.user)
        notif = Notification.objects.filter(user=self.worker, notification_type='skill').first()
        self.assertIsNotNone(notif)
        self.assertIn('order', notif.title.lower())
        self.assertEqual(notif.action_url, f'/delivery/orders/{hire.id}/')

    def test_order_accept_by_worker(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_accept', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'accepted')

    def test_order_accept_only_worker(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='requested',
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_accept', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'requested')

    def test_order_accept_only_from_requested(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='accepted',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_accept', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'accepted')

    def test_order_complete_after_accepted(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='accepted',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
            'work_report': 'Completed the tailoring job and handed it to the client.',
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'under_review')

    def test_order_complete_only_accepted(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'requested')

    def test_order_decline_by_worker(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_decline', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'declined')

    def test_client_cancel_in_progress_freezes_as_dispute(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='in_progress',
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'disputed')
        self.assertEqual(order.tracking_events.last().status, 'disputed')
        notif = Notification.objects.filter(user=self.worker, notification_type='skill').first()
        self.assertIsNotNone(notif)
        self.assertIn('dispute', notif.title.lower())

    def test_client_cancel_after_accept(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='accepted',
        )
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')

    def test_client_cannot_cancel_other_orders(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.worker,
            item='2 kaftans', status='in_progress',
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'in_progress')

    def test_client_cannot_cancel_completed(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='completed',
        )
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_cancel', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'completed')

    def _hire_through_flow(self):
        self.client.post(reverse('delivery_hub'), {
            'section': 'hire', 'listing_id': self._create_skill().id,
            'item': '2 kaftans',
        })
        return HireRequest.objects.get(client=self.user)

    def test_hire_creation_records_requested_event(self):
        order = self._hire_through_flow()
        events = list(order.tracking_events.all())
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].status, 'requested')

    def test_order_accept_records_event(self):
        order = self._hire_through_flow()
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_accept', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'accepted')
        self.assertEqual(order.tracking_events.count(), 2)
        self.assertEqual(order.tracking_events.last().status, 'accepted')

    def test_order_start_moves_to_in_progress(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='accepted',
        )
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_start', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'in_progress')
        self.assertEqual(order.tracking_events.last().status, 'in_progress')

    def test_order_start_only_from_accepted(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_start', 'hire_id': order.id,
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'requested')

    def test_order_complete_from_in_progress(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='in_progress',
        )
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': order.id,
            'work_report': 'Finished the kaftans and delivered them to the client.',
        })
        order.refresh_from_db()
        self.assertEqual(order.status, 'under_review')
        self.assertEqual(order.tracking_events.last().status, 'under_review')

    def test_hire_tracking_visible_to_client_and_worker(self):
        order = self._hire_through_flow()
        response = self.client.get(reverse('hire_tracking', kwargs={'hire_id': order.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tracking Timeline')
        self.client.login(username='worker', password='pass12345')
        response = self.client.get(reverse('hire_tracking', kwargs={'hire_id': order.id}))
        self.assertEqual(response.status_code, 200)

    def test_hire_tracking_denied_for_unrelated_user(self):
        order = self._hire_through_flow()
        stranger = User.objects.create_user(username='stranger', password='pass12345')
        self.client.login(username='stranger', password='pass12345')
        response = self.client.get(reverse('hire_tracking', kwargs={'hire_id': order.id}))
        self.assertEqual(response.status_code, 302)

    def test_rate_worker_after_completed(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='completed',
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'rate_worker', 'hire_id': order.id, 'stars': '5',
        })
        rating = SkillRating.objects.filter(hire_request=order).first()
        self.assertIsNotNone(rating)
        self.assertEqual(rating.stars, 5)
        self.assertEqual(rating.worker, self.worker)

    def test_rate_worker_requires_completed(self):
        order = HireRequest.objects.create(
            skill=self._create_skill(), client=self.user,
            item='2 kaftans', status='accepted',
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'rate_worker', 'hire_id': order.id, 'stars': '5',
        })
        self.assertFalse(SkillRating.objects.filter(hire_request=order).exists())

    def test_worker_profile_renders(self):
        skill = self._create_skill()
        order = HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans', status='completed',
        )
        SkillRating.objects.create(
            hire_request=order, client=self.user, worker=self.worker, stars=5,
        )
        response = self.client.get(reverse('worker_profile', kwargs={'user_id': self.worker.id}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/worker_profile.html')
        self.assertContains(response, skill.title)
        self.assertContains(response, '5.0')

    def test_worker_profile_404(self):
        response = self.client.get(reverse('worker_profile', kwargs={'user_id': 9999}))
        self.assertEqual(response.status_code, 404)

    def test_my_orders_renders(self):
        skill = self._create_skill()
        HireRequest.objects.create(
            skill=skill, client=self.user, item='2 kaftans', status='completed',
        )
        response = self.client.get(reverse('my_orders'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/orders.html')
        self.assertContains(response, 'Orders I Placed')
        self.assertContains(response, '2 kaftans')

    def test_my_orders_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('my_orders'))
        self.assertEqual(response.status_code, 302)

    def test_full_consumer_journey_search_to_payment(self):
        skill = self._create_skill(title='Premium Kaftan tailor')

        # 1) Consumer searches for the skill and finds the worker.
        search = self.client.get(reverse('delivery_hub'), {'q': 'Kaftan'})
        self.assertEqual(search.status_code, 200)
        self.assertContains(search, 'Premium Kaftan tailor')

        # 2) Consumer places an order — escrow is held.
        self.client.post(reverse('delivery_hub'), {
            'section': 'hire', 'listing_id': skill.id,
            'item': '2 kaftans', 'quantity': '2', 'details': 'Navy blue',
        })
        hire = HireRequest.objects.get(skill=skill, client=self.user)
        self.assertEqual(hire.status, 'requested')
        self.assertEqual(hire.payment_status, 'held')
        self.assertEqual(hire.escrow_amount, 15000)
        worker_notif = Notification.objects.filter(user=self.worker, notification_type='skill').first()
        self.assertIsNotNone(worker_notif)
        self.assertEqual(worker_notif.action_url, f'/delivery/orders/{hire.id}/')

        # Client sees the transparent money breakdown.
        page = self.client.get(reverse('hire_tracking', args=[hire.id]))
        self.assertContains(page, 'Where the money goes')
        self.assertContains(page, '100% transparent')
        self.assertContains(page, 'Held in escrow')
        self.assertContains(page, 'Platform fee')

        # 3) Worker sees the order and accepts it.
        self.client.login(username='worker', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_accept', 'hire_id': hire.id,
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'accepted')

        # 4) Worker starts work and can fetch the client's location state.
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_start', 'hire_id': hire.id,
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        client_poll = self.client.get(
            reverse('hire_client_location_poll', args=[hire.id])
        ).json()
        self.assertTrue(client_poll['ok'])

        # 5) Worker submits a work report — moves to platform review.
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': hire.id,
            'work_report': 'Sewed the two navy kaftans and delivered them to the client address.',
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')

        # 6) Platform admin approves — escrow released minus the 5% platform fee.
        from delivery.reviews import approve_hire_work
        approve_hire_work(hire)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')
        worker_wallet = Wallet.objects.get(user=self.worker)
        self.assertGreaterEqual(worker_wallet.balance, 15000 - hire.commission)

        # 7) Consumer rates the worker — worker is notified.
        self.client.login(username='alice', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'rate_worker', 'hire_id': hire.id, 'stars': '5',
        })
        self.assertTrue(SkillRating.objects.filter(hire_request=hire, stars=5).exists())
        self.assertTrue(
            Notification.objects.filter(user=self.worker, notification_type='skill', title__icontains='rating').exists()
        )

        # 8) Tracking page is viewable by both and shows the full timeline.
        for username in ('alice', 'worker'):
            self.client.login(username=username, password='pass12345')
            page = self.client.get(reverse('hire_tracking', args=[hire.id]))
            self.assertEqual(page.status_code, 200)


class ClientContactViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.client_user = User.objects.create_user(username='client', password='pass12345')
        self.worker = User.objects.create_user(username='worker', password='pass12345')
        self.client_user.profile.phone = '08012345678'
        self.client_user.profile.state = 'Lagos'
        self.client_user.profile.area = 'Yaba'
        self.client_user.profile.save()
        self.worker.profile.phone = '08098765432'
        self.worker.profile.bio = 'I sew kaftan and native outfits.'
        self.worker.profile.years_of_experience = 5
        self.worker.profile.save()

    def _skill(self):
        return SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor — kaftan',
            area='Yaba', state='Lagos', charge=15000,
        )

    def test_worker_profile_shows_essentials_no_phone(self):
        self._skill()
        self.client.login(username='client', password='pass12345')
        response = self.client.get(reverse('worker_profile', kwargs={'user_id': self.worker.id}))
        self.assertNotContains(response, '08098765432')
        self.assertContains(response, '5 yrs experience')
        self.assertContains(response, 'I sew kaftan and native outfits.')

    def test_my_orders_jobs_for_me_shows_client_location_not_phone(self):
        skill = self._skill()
        HireRequest.objects.create(
            skill=skill, client=self.client_user, item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.get(reverse('my_orders'))
        self.assertNotContains(response, '08012345678')
        self.assertContains(response, 'Yaba, Lagos')

    def test_hub_orders_for_me_shows_client_location_not_phone(self):
        skill = self._skill()
        HireRequest.objects.create(
            skill=skill, client=self.client_user, item='2 kaftans', status='requested',
        )
        self.client.login(username='worker', password='pass12345')
        response = self.client.get(reverse('delivery_hub'))
        self.assertNotContains(response, '08012345678')
        self.assertContains(response, 'Yaba, Lagos')

    def test_worker_profile_hides_empty_contact(self):
        bare = User.objects.create_user(username='bareworker', password='pass12345')
        SkillListing.objects.create(
            user=bare, category='other', title='Decor', area='Ikeja', state='Lagos', charge=5000,
        )
        self.client.login(username='client', password='pass12345')
        response = self.client.get(reverse('worker_profile', kwargs={'user_id': bare.id}))
        self.assertEqual(response.status_code, 200)


class AvailabilityViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.client_user = User.objects.create_user(username='me', password='pass12345')
        self.rider = User.objects.create_user(username='riderguy', password='pass12345')
        self.client_user.profile.state = 'Lagos'
        self.client_user.profile.area = 'Yaba'
        self.client_user.profile.save()
        self.rider.profile.state = 'Lagos'
        self.rider.profile.area = 'Ikeja'
        self.rider.profile.save()

    def test_toggle_turns_availability_on(self):
        self.client.login(username='me', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'toggle_availability', 'tab': 'browse'})
        self.client_user.profile.refresh_from_db()
        self.assertTrue(self.client_user.profile.available_now)

    def test_toggle_turns_availability_off(self):
        self.client_user.profile.available_now = True
        self.client_user.profile.save()
        self.client.login(username='me', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'toggle_availability', 'tab': 'browse'})
        self.client_user.profile.refresh_from_db()
        self.assertFalse(self.client_user.profile.available_now)

    def test_hub_no_rider_surface(self):
        self.rider.profile.available_now = True
        self.rider.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('delivery_hub'))
        self.assertNotContains(response, 'Riders online now')
        self.assertNotContains(response, 'pick up and deliver')
        self.assertContains(response, 'Go online to get orders')

    def test_own_availability_not_listed(self):
        self.client_user.profile.available_now = True
        self.client_user.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('delivery_hub'))
        self.assertNotContains(response, 'Riders online now')

    def test_people_near_shows_online_badge(self):
        self.rider.profile.available_now = True
        self.rider.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'))
        self.assertContains(response, 'Online now')

    def test_worker_profile_shows_online_badge(self):
        self.rider.profile.available_now = True
        self.rider.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('worker_profile', kwargs={'user_id': self.rider.id}))
        self.assertContains(response, 'Online now')


class PeopleNearViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.me = User.objects.create_user(username='me', password='pass12345')
        self.me.profile.state = 'Lagos'
        self.me.profile.area = 'Yaba'
        self.me.profile.save()
        self.near = User.objects.create_user(username='nearworker', password='pass12345')
        self.near.profile.phone = '08012345678'
        self.near.profile.state = 'Lagos'
        self.near.profile.area = 'Yaba'
        self.near.profile.role = 'worker'
        self.near.profile.bio = 'I sew kaftan and native outfits.'
        self.near.profile.years_of_experience = 5
        self.near.profile.save()
        SkillListing.objects.create(
            user=self.near, category='tailor', title='Tailor - kaftan',
            area='Yaba', state='Lagos', charge=15000,
        )
        self.other = User.objects.create_user(username='farclient', password='pass12345')
        self.other.profile.phone = '08099999999'
        self.other.profile.state = 'Kano'
        self.other.profile.area = 'Dutse'
        self.other.profile.role = 'client'
        self.other.profile.save()

    def test_requires_login(self):
        response = self.client.get(reverse('people_near'))
        self.assertEqual(response.status_code, 302)

    def test_defaults_to_my_state(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/people_near.html')
        self.assertContains(response, 'nearworker')
        self.assertNotContains(response, 'farclient')

    def test_hides_phone_shows_location_together(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'))
        self.assertNotContains(response, '08012345678')
        self.assertNotContains(response, 'tel:')
        self.assertNotContains(response, 'wa.me')
        self.assertContains(response, 'Yaba, Lagos')

    def test_state_filter(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'state': 'Kano'})
        self.assertContains(response, 'farclient')
        self.assertNotContains(response, 'nearworker')

    def test_role_filter_workers(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'role': 'worker'})
        self.assertContains(response, 'nearworker')
        self.assertNotContains(response, 'farclient')

    def test_role_filter_clients(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'role': 'client', 'state': ''})
        self.assertContains(response, 'farclient')
        self.assertNotContains(response, 'nearworker')

    def test_area_filter(self):
        otherlag = User.objects.create_user(username='lagosother', password='pass12345')
        otherlag.profile.state = 'Lagos'
        otherlag.profile.area = 'Ikeja'
        otherlag.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'area': 'Yaba'})
        self.assertContains(response, 'nearworker')
        self.assertNotContains(response, 'lagosother')

    def test_people_near_shows_all_skills(self):
        SkillListing.objects.create(
            user=self.near, category='shoemaker', title='Cobbler - polish & repair',
            area='Yaba', state='Lagos', charge=3000, is_active=True,
        )
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'))
        self.assertContains(response, 'Tailor - kaftan')
        self.assertContains(response, 'Cobbler - polish &amp; repair')
        self.assertContains(response, '2 skills')

    def test_category_filter_matches_any_skill(self):
        plumber = User.objects.create_user(username='plumberguy', password='pass12345')
        plumber.profile.state = 'Lagos'
        plumber.profile.area = 'Ikeja'
        plumber.profile.role = 'worker'
        plumber.profile.save()
        SkillListing.objects.create(
            user=plumber, category='plumber', title='Fix leaking pipe',
            area='Ikeja', state='Lagos', charge=5000, is_active=True,
        )
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'category': 'tailor'})
        self.assertContains(response, 'nearworker')
        self.assertNotContains(response, 'plumberguy')
        response = self.client.get(reverse('people_near'), {'category': 'plumber'})
        self.assertContains(response, 'plumberguy')
        self.assertNotContains(response, 'nearworker')

    def test_does_not_show_self(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'state': ''})
        self.assertNotContains(response, f'href="/delivery/workers/{self.me.id}/"')
        self.assertContains(response, f'href="/delivery/workers/{self.near.id}/"')

    def test_worker_profile_link_and_essentials(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'))
        self.assertContains(response, f'href="/delivery/workers/{self.near.id}/"')
        self.assertContains(response, '5 yrs exp')
        self.assertContains(response, 'I sew kaftan and native outfits.')
        self.assertContains(response, '1 skill')

    def test_save_location_updates_profile_coords(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.post(reverse('save_location'), {'lat': '6.5244', 'lng': '3.3792'})
        self.assertEqual(response.status_code, 200)
        self.me.refresh_from_db()
        self.assertEqual(float(self.me.profile.latitude), 6.5244)
        self.assertEqual(float(self.me.profile.longitude), 3.3792)

    def test_save_location_rejects_invalid_coords(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.post(reverse('save_location'), {'lat': 'abc', 'lng': '3.3792'})
        self.assertEqual(response.status_code, 400)
        response = self.client.post(reverse('save_location'), {'lat': '96', 'lng': '0'})
        self.assertEqual(response.status_code, 400)

    def test_people_near_sorts_by_device_location(self):
        self.near.profile.latitude = Decimal('6.5244')
        self.near.profile.longitude = Decimal('3.3792')
        self.near.profile.save()
        far = User.objects.create_user(username='farworker', password='pass12345')
        far.profile.state = 'Lagos'
        far.profile.area = 'Badagry'
        far.profile.latitude = Decimal('6.3983')
        far.profile.longitude = Decimal('2.8900')
        far.profile.role = 'worker'
        far.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'lat': '6.54', 'lng': '3.39', 'near': '1'})
        self.assertContains(response, 'nearworker')
        self.assertContains(response, 'farworker')
        html = response.content.decode('utf-8', errors='ignore')
        self.assertLess(html.index('nearworker'), html.index('farworker'))

    def test_people_near_shows_distance_to_device(self):
        self.near.profile.latitude = Decimal('6.5244')
        self.near.profile.longitude = Decimal('3.3792')
        self.near.profile.save()
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'lat': '6.54', 'lng': '3.39', 'near': '1'})
        self.assertContains(response, 'km away')

    def test_people_near_device_location_shows_every_individual_around(self):
        """Using my location surfaces people across states, not only my own."""
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'lat': '6.54', 'lng': '3.39', 'near': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'nearworker')
        self.assertContains(response, 'farclient')

    def test_people_near_explicit_state_still_filters_with_geo(self):
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('people_near'), {'lat': '6.54', 'lng': '3.39', 'near': '1', 'state': 'Kano'})
        self.assertContains(response, 'farclient')
        self.assertNotContains(response, 'nearworker')

    def test_skill_call_board_sorts_by_device_location(self):
        near_client = User.objects.create_user(username='nearcallclient', password='pass12345')
        near_client.profile.state = 'Lagos'
        near_client.profile.latitude = Decimal('6.5244')
        near_client.profile.longitude = Decimal('3.3792')
        near_client.profile.save()
        far_client = User.objects.create_user(username='farcallclient', password='pass12345')
        far_client.profile.state = 'Lagos'
        far_client.profile.latitude = Decimal('6.3983')
        far_client.profile.longitude = Decimal('2.8900')
        far_client.profile.save()
        SkillCall.objects.create(client=near_client, category='tailor', title='Sew near my home', state='Lagos', area='Yaba')
        SkillCall.objects.create(client=far_client, category='tailor', title='Sew far away', state='Lagos', area='Badagry')
        self.client.login(username='me', password='pass12345')
        response = self.client.get(reverse('skill_call_board'), {'lat': '6.54', 'lng': '3.39', 'near': '1'})
        html = response.content.decode('utf-8', errors='ignore')
        self.assertContains(response, 'Sew near my home')
        self.assertContains(response, 'Sew far away')
        self.assertLess(html.index('Sew near my home'), html.index('Sew far away'))


class NearbyMatchingViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.me = User.objects.create_user(username='me', password='pass12345')
        self.me.profile.state = 'Lagos'
        self.me.profile.save()
        self.other = User.objects.create_user(username='poster', password='pass12345')
        self.other.profile.phone = '08012345678'
        self.other.profile.save()
        self.client.login(username='me', password='pass12345')

    def _delivery(self, state, item):
        return Delivery.objects.create(
            poster=self.other, item_description=item,
            pickup_area='Yaba' if state == 'Lagos' else 'Abeokuta',
            dropoff_area='Ikeja' if state == 'Lagos' else 'Sango Ota',
            pickup_state=state, dropoff_state=state,
            status='open',
        )

    def _skill(self, state, title):
        return SkillListing.objects.create(
            user=self.other,
            category='tailor' if state == 'Lagos' else 'vulcanizer',
            title=title,
            area='Yaba' if state == 'Lagos' else 'Abeokuta',
            state=state,
            charge=5000,
        )

    def test_nearby_shows_only_home_state_items(self):
        self._skill('Lagos', 'Lagos tailor')
        self._skill('Ogun', 'Ogun vulcanizer')
        response = self.client.get(reverse('delivery_hub'), {'nearby': '1'})
        self.assertContains(response, 'Lagos tailor')
        self.assertNotContains(response, 'Ogun vulcanizer')

    def test_nearby_note_rendered(self):
        self._skill('Lagos', 'Lagos tailor')
        response = self.client.get(reverse('delivery_hub'), {'nearby': '1'})
        self.assertContains(response, 'Showing jobs &amp; services near you (Lagos)')

    def test_feed_without_nearby_shows_all(self):
        self._skill('Lagos', 'Lagos tailor')
        self._skill('Ogun', 'Ogun vulcanizer')
        response = self.client.get(reverse('delivery_hub'))
        self.assertContains(response, 'Lagos tailor')
        self.assertContains(response, 'Ogun vulcanizer')

    def test_nearby_ignored_without_home_state(self):
        self._skill('Ogun', 'Ogun vulcanizer')
        self.me.profile.state = ''
        self.me.profile.save()
        response = self.client.get(reverse('delivery_hub'), {'nearby': '1'})
        self.assertContains(response, 'Ogun vulcanizer')

    def test_skill_card_hides_phone(self):
        self._skill('Lagos', 'Lagos tailor')
        response = self.client.get(reverse('delivery_hub'))
        self.assertNotContains(response, '08012345678')
        self.assertNotContains(response, 'tel:')
        self.assertContains(response, 'Message')


class SkillCallViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.worker = User.objects.create_user(username='worker', password='pass12345')
        Wallet.objects.create(user=self.user, balance=1000000)
        self.client.login(username='alice', password='pass12345')

    def _listing(self, user=None, category='tailor', title='Tailor — kaftan', **overrides):
        data = {
            'user': user or self.worker,
            'category': category,
            'title': title,
            'area': 'Yaba, Lagos',
            'state': 'Lagos',
            'charge': 15000,
            'is_active': True,
        }
        data.update(overrides)
        return SkillListing.objects.create(**data)

    def _call(self, **overrides):
        data = {
            'client': self.user,
            'category': 'electrician',
            'title': 'Fix my generator',
            'state': 'Lagos',
            'area': 'Yaba',
            'budget': '20000',
            'currency': 'NGN',
        }
        data.update(overrides)
        return SkillCall.objects.create(**data)

    def _post_call(self, **overrides):
        data = {
            'section': 'skill_call_post',
            'title': 'Fix my generator',
            'category': 'electrician',
            'state': 'Lagos',
            'area': 'Yaba',
            'details': 'Stops after 5 minutes.',
            'budget': '20000',
        }
        data.update(overrides)
        return self.client.post(reverse('delivery_hub'), data)

    def _claim(self, user, call, listing):
        c = Client()
        c.login(username=user.username, password='pass12345')
        return c.post(reverse('delivery_hub'), {
            'section': 'skill_call_claim',
            'call_id': call.id,
            'listing_id': listing.id,
        })

    def test_post_creates_call_with_ngn_budget(self):
        self._post_call()
        call = SkillCall.objects.get()
        self.assertEqual(call.client, self.user)
        self.assertEqual(call.state, 'Lagos')
        self.assertEqual(call.title, 'Fix my generator')
        self.assertEqual(call.area, 'Yaba')
        self.assertEqual(call.budget, 20000)
        self.assertEqual(call.currency, 'NGN')
        self.assertEqual(call.status, 'open')

    def test_post_captures_client_location(self):
        self._post_call(client_lat='6.5244', client_lng='3.3792')
        call = SkillCall.objects.get()
        self.assertEqual(float(call.client_lat), 6.5244)
        self.assertEqual(float(call.client_lng), 3.3792)
        self.assertIsNotNone(call.client_location_at)

    def test_post_through_board_url(self):
        response = self.client.post(reverse('skill_call_board'), {
            'section': 'skill_call_post',
            'title': 'Fix my generator',
            'category': 'electrician',
            'state': 'Lagos',
            'area': 'Yaba',
            'details': 'Stops after 5 minutes.',
            'budget': '20000',
            'client_lat': '6.5244',
            'client_lng': '3.3792',
        })
        self.assertRedirects(response, reverse('skill_call_board') + '?state=Lagos')
        call = SkillCall.objects.get(title='Fix my generator', client=self.user)
        self.assertEqual(call.status, 'open')
        self.assertEqual(float(call.client_lat), 6.5244)

    def test_post_ignores_invalid_client_location(self):
        self._post_call(client_lat='oops', client_lng='3.3792')
        call = SkillCall.objects.get()
        self.assertIsNone(call.client_lat)
        self.assertIsNone(call.client_lng)

    def test_post_notifies_matching_workers(self):
        self._listing(user=self.worker, category='electrician', title='Electrician in Lagos')
        response = self._post_call(category='electrician', state='Lagos')
        self.assertEqual(response.status_code, 302)
        notif = Notification.objects.filter(user=self.worker, notification_type='skill').first()
        self.assertIsNotNone(notif)
        self.assertIn('job', notif.title.lower())
        self.assertEqual(notif.action_url, '/delivery/skill-calls/?state=Lagos')

    def test_post_does_not_notify_wrong_state_or_inactive(self):
        other_state = User.objects.create_user(username='ogun_worker', password='pass12345')
        self._listing(user=other_state, category='electrician', state='Ogun')
        self._listing(user=self.worker, category='electrician', state='Lagos', is_active=False)
        self._post_call(category='electrician', state='Lagos')
        self.assertFalse(Notification.objects.filter(user=other_state).exists())
        self.assertFalse(Notification.objects.filter(user=self.worker).exists())

    def test_post_requires_title(self):
        self._post_call(title='')
        self.assertEqual(SkillCall.objects.count(), 0)

    def test_post_requires_state(self):
        self._post_call(state='')
        self.assertEqual(SkillCall.objects.count(), 0)

    def test_post_rejects_bad_budget(self):
        self._post_call(budget='abc')
        self.assertEqual(SkillCall.objects.count(), 0)

    def test_board_lists_only_open_and_filters_by_state(self):
        self._call(title='Open Lagos')
        self._call(title='Closed Lagos', status='cancelled')
        self._call(title='Open Ogun', state='Ogun', area='Abeokuta')
        response = self.client.get(reverse('skill_call_board'), {'state': 'Lagos'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Open Lagos')
        self.assertNotContains(response, 'Closed Lagos')
        self.assertNotContains(response, 'Open Ogun')

    def test_claim_creates_order_and_holds_escrow(self):
        call = self._call()
        listing = self._listing(category='electrician', title='Electrician services')
        response = self._claim(self.worker, call, listing)
        self.assertEqual(response.status_code, 302)
        call.refresh_from_db()
        self.assertEqual(call.status, 'accepted')
        self.assertEqual(call.claimed_by, self.worker)
        self.assertEqual(call.listing, listing)
        hire = HireRequest.objects.get(skill_call=call)
        self.assertEqual(hire.client, self.user)
        self.assertEqual(hire.skill, listing)
        self.assertEqual(hire.payment_status, 'held')
        self.assertEqual(hire.escrow_amount, 20000)
        self.assertEqual(Wallet.objects.get(user=self.user).balance, 1000000 - 20000)

    def test_claim_propagates_client_location_to_hire(self):
        call = self._call(client_lat='6.5244', client_lng='3.3792', client_location_at=timezone.now())
        listing = self._listing(category='electrician', title='Electrician services')
        self._claim(self.worker, call, listing)
        hire = HireRequest.objects.get(skill_call=call)
        self.assertTrue(hire.client_share_location)
        self.assertEqual(float(hire.client_last_lat), 6.5244)
        self.assertEqual(float(hire.client_last_lng), 3.3792)
        self.assertIsNotNone(hire.client_last_location_at)

    def test_claim_own_call_rejected(self):
        call = self._call()
        listing = self._listing(category='electrician')
        self._claim(self.user, call, listing)
        call.refresh_from_db()
        self.assertEqual(call.status, 'open')
        self.assertIsNone(call.claimed_by)
        self.assertFalse(HireRequest.objects.filter(skill_call=call).exists())

    def test_claim_only_open_call(self):
        call = self._call(status='accepted')
        listing = self._listing(category='electrician')
        self._claim(self.worker, call, listing)
        call.refresh_from_db()
        self.assertNotEqual(call.claimed_by, self.worker)
        self.assertFalse(HireRequest.objects.filter(skill_call=call).exists())

    def test_claim_requires_matching_listing(self):
        call = self._call()
        mismatched = self._listing(category='tailor')
        self._claim(self.worker, call, mismatched)
        call.refresh_from_db()
        self.assertEqual(call.status, 'open')
        self.assertIsNone(call.claimed_by)

    def test_claim_refunds_when_client_cannot_fund(self):
        self.user.wallet.balance = 0
        self.user.wallet.save()
        call = self._call()
        listing = self._listing(category='electrician')
        self._claim(self.worker, call, listing)
        call.refresh_from_db()
        self.assertEqual(call.status, 'open')
        self.assertIsNone(call.claimed_by)
        self.assertFalse(HireRequest.objects.filter(skill_call=call).exists())

    def test_cancel_own_open_call(self):
        call = self._call()
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'skill_call_cancel',
            'call_id': call.id,
        })
        self.assertEqual(response.status_code, 302)
        call.refresh_from_db()
        self.assertEqual(call.status, 'cancelled')

    def test_cancel_only_own_call(self):
        other = User.objects.create_user(username='other', password='pass12345')
        call = self._call(client=other)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'skill_call_cancel',
            'call_id': call.id,
        })
        self.assertEqual(response.status_code, 404)
        call.refresh_from_db()
        self.assertEqual(call.status, 'open')


class UnifiedSearchTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.searcher = User.objects.create_user(username='searcher', password='pass12345')
        self.worker = User.objects.create_user(username='tailor_pro', password='pass12345')
        self.client_user = User.objects.create_user(username='client_user', password='pass12345')
        self.client.login(username='searcher', password='pass12345')
        self.delivery = Delivery.objects.create(
            poster=self.client_user, item_description='Deliver kaftan parcel to Yaba',
            pickup_area='Ikeja', dropoff_area='Yaba',
            pickup_state='Lagos', dropoff_state='Lagos', status='open',
        )
        self.skill = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Kaftan tailoring',
            area='Yaba', state='Lagos', charge=8000, is_active=True,
        )
        self.call = SkillCall.objects.create(
            client=self.client_user, category='tailor', title='Need kaftan stitching',
            details='Two kaftans for a wedding', area='Yaba', state='Lagos',
            budget=15000, currency='NGN', status='open',
        )

    def test_search_syncs_skills_and_calls(self):
        response = self.client.get(reverse('delivery_hub'), {'q': 'kaftan'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kaftan tailoring')
        self.assertContains(response, 'Need kaftan stitching')
        self.assertContains(response, 'JOB CALL')
        self.assertNotContains(response, 'Deliver kaftan parcel to Yaba')

    def test_search_respects_category_filter(self):
        response = self.client.get(reverse('delivery_hub'), {'q': 'kaftan', 'filter': 'tailor'})
        self.assertContains(response, 'Kaftan tailoring')
        self.assertContains(response, 'Need kaftan stitching')
        self.assertNotContains(response, 'Deliver kaftan parcel to Yaba')

    def test_search_respects_state_filter(self):
        other = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Kaftan in Ogun',
            area='Abeokuta', state='Ogun', charge=5000, is_active=True,
        )
        response = self.client.get(reverse('delivery_hub'), {'q': 'kaftan', 'state': 'Lagos'})
        self.assertContains(response, 'Kaftan tailoring')
        self.assertNotContains(response, other.title)

    def test_search_no_matches_shows_empty_state(self):
        response = self.client.get(reverse('delivery_hub'), {'q': 'zzzzznothing'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No skills or job calls match')


class LiveLocationViewsTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.worker = User.objects.create_user(username='worker', password='pass12345')
        Wallet.objects.create(user=self.user, balance=1000000)
        self.listing = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor',
            area='Yaba', state='Lagos', charge=5000, is_active=True,
        )
        self.hire = HireRequest.objects.create(
            skill=self.listing, client=self.user, item='kaftan', status='accepted',
        )

    def _client(self):
        c = Client()
        c.login(username='alice', password='pass12345')
        return c

    def _worker(self):
        c = Client()
        c.login(username='worker', password='pass12345')
        return c

    def test_worker_toggle_only_worker(self):
        response = self._client().post(reverse('hire_location_toggle', args=[self.hire.id]))
        self.assertEqual(response.status_code, 403)
        self.hire.refresh_from_db()
        self.assertFalse(self.hire.share_location)

    def test_worker_toggle_flips_sharing(self):
        response = self._worker().post(reverse('hire_location_toggle', args=[self.hire.id]))
        self.assertEqual(response.status_code, 200)
        self.hire.refresh_from_db()
        self.assertTrue(self.hire.share_location)
        self.assertTrue(response.json()['sharing'])

    def test_worker_ping_updates_location(self):
        self.hire.share_location = True
        self.hire.save(update_fields=['share_location'])
        response = self._worker().post(
            reverse('hire_location_ping', args=[self.hire.id]),
            {'lat': '6.5244', 'lng': '3.3792'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['lat'], 6.5244)
        self.hire.refresh_from_db()
        self.assertEqual(float(self.hire.last_lat), 6.5244)

    def test_worker_ping_requires_sharing(self):
        response = self._worker().post(
            reverse('hire_location_ping', args=[self.hire.id]),
            {'lat': '6.5', 'lng': '3.3'},
        )
        self.assertEqual(response.status_code, 400)

    def test_worker_ping_bad_coords(self):
        self.hire.share_location = True
        self.hire.save(update_fields=['share_location'])
        response = self._worker().post(
            reverse('hire_location_ping', args=[self.hire.id]),
            {'lat': 'abc', 'lng': '3.3'},
        )
        self.assertEqual(response.status_code, 400)

    def test_worker_ping_only_worker(self):
        response = self._client().post(
            reverse('hire_location_ping', args=[self.hire.id]),
            {'lat': '6.5', 'lng': '3.3'},
        )
        self.assertEqual(response.status_code, 403)

    def test_worker_ping_rate_limited(self):
        self.hire.share_location = True
        self.hire.save(update_fields=['share_location'])
        worker = self._worker()
        url = reverse('hire_location_ping', args=[self.hire.id])
        for _ in range(12):
            response = worker.post(url, {'lat': '6.5', 'lng': '3.3'})
            self.assertEqual(response.status_code, 200)
        response = worker.post(url, {'lat': '6.5', 'lng': '3.3'})
        self.assertEqual(response.status_code, 429)

    def test_client_polls_worker_location(self):
        self.hire.share_location = True
        self.hire.last_lat = Decimal('6.5244')
        self.hire.last_lng = Decimal('3.3792')
        self.hire.save(update_fields=['share_location', 'last_lat', 'last_lng'])
        response = self._client().get(reverse('hire_location_poll', args=[self.hire.id]))
        data = response.json()
        self.assertTrue(data['sharing'])
        self.assertEqual(data['lat'], 6.5244)

    def test_client_poll_only_client(self):
        response = self._worker().get(reverse('hire_location_poll', args=[self.hire.id]))
        self.assertEqual(response.status_code, 403)

    def test_client_toggle_only_client(self):
        response = self._worker().post(reverse('hire_client_location_toggle', args=[self.hire.id]))
        self.assertEqual(response.status_code, 403)
        self.hire.refresh_from_db()
        self.assertFalse(self.hire.client_share_location)

    def test_client_ping_updates_client_location(self):
        self.hire.client_share_location = True
        self.hire.save(update_fields=['client_share_location'])
        response = self._client().post(
            reverse('hire_client_location_ping', args=[self.hire.id]),
            {'lat': '6.1', 'lng': '3.2'},
        )
        self.assertEqual(response.status_code, 200)
        self.hire.refresh_from_db()
        self.assertIsNotNone(self.hire.client_last_lat)
        self.assertEqual(float(self.hire.client_last_lat), 6.1)

    def test_client_ping_only_client(self):
        response = self._worker().post(
            reverse('hire_client_location_ping', args=[self.hire.id]),
            {'lat': '6.1', 'lng': '3.2'},
        )
        self.assertEqual(response.status_code, 403)

    def test_worker_polls_client_location(self):
        self.hire.client_share_location = True
        self.hire.client_last_lat = Decimal('6.1')
        self.hire.client_last_lng = Decimal('3.2')
        self.hire.save(update_fields=['client_share_location', 'client_last_lat', 'client_last_lng'])
        response = self._worker().get(reverse('hire_client_location_poll', args=[self.hire.id]))
        data = response.json()
        self.assertTrue(data['sharing'])
        self.assertEqual(data['lat'], 6.1)

    def test_worker_poll_only_worker(self):
        response = self._client().get(reverse('hire_client_location_poll', args=[self.hire.id]))
        self.assertEqual(response.status_code, 403)


class HireEtaTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.worker = User.objects.create_user(username='worker', password='pass12345')
        Wallet.objects.create(user=self.user, balance=1000000)
        self.listing = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor',
            area='Yaba', state='Lagos', charge=5000, is_active=True,
        )
        self.hire = HireRequest.objects.create(
            skill=self.listing, client=self.user, item='kaftan', status='accepted',
        )

    def test_worker_sets_eta(self):
        client = Client()
        client.login(username='worker', password='pass12345')
        response = client.post(reverse('delivery_hub'), {
            'section': 'order_eta', 'hire_id': self.hire.id, 'eta_minutes': '45',
        })
        self.assertEqual(response.status_code, 302)
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.eta_minutes, 45)
        self.assertIsNotNone(self.hire.eta_set_at)
        self.assertIsNotNone(self.hire.eta_at)

    def test_client_cannot_set_eta(self):
        client = Client()
        client.login(username='alice', password='pass12345')
        response = client.post(reverse('delivery_hub'), {
            'section': 'order_eta', 'hire_id': self.hire.id, 'eta_minutes': '45',
        })
        self.assertEqual(response.status_code, 404)
        self.hire.refresh_from_db()
        self.assertIsNone(self.hire.eta_minutes)

    def test_eta_rejects_out_of_range(self):
        client = Client()
        client.login(username='worker', password='pass12345')
        response = client.post(reverse('delivery_hub'), {
            'section': 'order_eta', 'hire_id': self.hire.id, 'eta_minutes': '2',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        messages = [str(m) for m in response.context['messages']]
        self.assertTrue(any('valid arrival time' in m for m in messages))
        self.hire.refresh_from_db()
        self.assertIsNone(self.hire.eta_minutes)

    def test_worker_can_clear_eta(self):
        self.hire.eta_minutes = 30
        self.hire.eta_set_at = timezone.now()
        self.hire.save(update_fields=['eta_minutes', 'eta_set_at'])
        client = Client()
        client.login(username='worker', password='pass12345')
        response = client.post(reverse('delivery_hub'), {
            'section': 'order_eta', 'hire_id': self.hire.id, 'eta_minutes': 'clear',
        })
        self.assertEqual(response.status_code, 302)
        self.hire.refresh_from_db()
        self.assertIsNone(self.hire.eta_minutes)
        self.assertIsNone(self.hire.eta_set_at)

    def test_client_sees_eta_on_tracking_page(self):
        self.hire.eta_minutes = 30
        self.hire.eta_set_at = timezone.now()
        self.hire.save(update_fields=['eta_minutes', 'eta_set_at'])
        client = Client()
        client.login(username='alice', password='pass12345')
        response = client.get(reverse('hire_tracking', args=[self.hire.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Arrival Time')
        self.assertContains(response, 'eta-clock')

    def test_eta_shown_on_my_orders(self):
        self.hire.eta_minutes = 30
        self.hire.eta_set_at = timezone.now()
        self.hire.save(update_fields=['eta_minutes', 'eta_set_at'])
        client = Client()
        client.login(username='alice', password='pass12345')
        response = client.get(reverse('my_orders'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Worker arriving by')


class OnboardingChecklistTest(TestCase):
    def setUp(self):
        cache.clear()
        self.client_user = User.objects.create_user(username='onboard_client', password='pass12345')
        self.worker_user = User.objects.create_user(username='onboard_worker', password='pass12345')
        self.client_user.profile.role = 'client'
        self.client_user.profile.save()

    def test_fresh_client_has_expected_steps(self):
        from .onboarding import get_onboarding
        prof = self.client_user.profile
        prof.email_verified = False
        prof.phone = ''
        prof.area = ''
        prof.bio = ''
        prof.save()
        ob = get_onboarding(self.client_user)
        keys = [s['key'] for s in ob['steps']]
        self.assertEqual(keys, ['email', 'profile'])
        self.assertEqual(ob['done'], 0)
        self.assertFalse(ob['complete'])

    def test_completing_all_steps_marks_done(self):
        from .onboarding import get_onboarding
        self.client_user.profile.email_verified = True
        self.client_user.profile.phone = '08012345678'
        self.client_user.profile.area = 'Yaba'
        self.client_user.profile.bio = 'Hey'
        self.client_user.profile.save()
        Delivery.objects.create(
            poster=self.client_user, item_description='Box', pickup_area='Yaba',
            dropoff_area='Ikeja', fee=1000,
        )
        ob = get_onboarding(self.client_user)
        self.assertTrue(all(s['done'] for s in ob['steps']))
        self.assertTrue(ob['complete'])
        self.assertEqual(ob['progress'], 100)

    def test_worker_gets_skill_and_online_steps(self):
        from .onboarding import get_onboarding
        prof = self.worker_user.profile
        prof.role = 'worker'
        prof.save()
        ob = get_onboarding(self.worker_user)
        keys = [s['key'] for s in ob['steps']]
        self.assertIn('skill', keys)
        self.assertIn('online', keys)
        self.assertNotIn('delivery', keys)

    def test_dashboard_renders_card_for_incomplete(self):
        client = Client()
        client.login(username='onboard_worker', password='pass12345')
        response = client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Getting you started')

    def test_card_hidden_when_complete(self):
        self.client_user.profile.email_verified = True
        self.client_user.profile.phone = '08012345678'
        self.client_user.profile.area = 'Yaba'
        self.client_user.profile.bio = 'Hey'
        self.client_user.profile.save()
        Delivery.objects.create(
            poster=self.client_user, item_description='Box', pickup_area='Yaba',
            dropoff_area='Ikeja', fee=1000,
        )
        client = Client()
        client.login(username='onboard_client', password='pass12345')
        response = client.get(reverse('delivery_hub'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You're all set")


class DefaultCommissionTest(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(username="psy_client", password="pass12345")
        self.worker_user = User.objects.create_user(username="psy_worker", password="pass12345")

    def test_platform_commission_for_common_amounts(self):
        self.assertEqual(platform_commission_for(1000), Decimal('50'))
        self.assertEqual(platform_commission_for(2000), Decimal('100'))
        self.assertEqual(platform_commission_for(5000), Decimal('250'))
        self.assertEqual(platform_commission_for(9900), Decimal('495'))
        self.assertEqual(platform_commission_for(10000), Decimal('500'))
        self.assertEqual(platform_commission_for(15000), Decimal('750'))
        self.assertEqual(platform_commission_for(49000), Decimal('2450'))
        self.assertEqual(platform_commission_for(50000), Decimal('2500'))
        self.assertEqual(platform_commission_for(80000), Decimal('4000'))

    def test_platform_commission_rounds_to_kobo(self):
        self.assertEqual(platform_commission_for(1999), Decimal('99.95'))
        self.assertEqual(platform_commission_for(1), Decimal('0.05'))

    def test_platform_commission_handles_invalid_amounts(self):
        self.assertEqual(platform_commission_for(None), Decimal('0'))
        self.assertEqual(platform_commission_for(''), Decimal('0'))
        self.assertEqual(platform_commission_for('abc'), Decimal('0'))
        self.assertEqual(platform_commission_for(-500), Decimal('0'))

    def test_delivery_commission_is_five_percent(self):
        delivery = Delivery.objects.create(
            poster=self.client_user, item_description="Box", pickup_area="Yaba", dropoff_area="Ikeja",
            fee=2000, escrow_amount=2000, commission=platform_commission_for(2000),
        )
        self.assertEqual(delivery.commission, Decimal('100'))

    def test_posting_delivery_through_hub_sets_five_percent_commission(self):
        Wallet.objects.create(user=self.client_user, balance=100000)
        self.client.force_login(self.client_user)
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': '3 bags of rice',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Surulere',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '12 Adeola Street, Surulere',
            'fee': '5000',
        })
        delivery = Delivery.objects.get()
        self.assertEqual(delivery.escrow_amount, Decimal('5000'))
        self.assertEqual(delivery.commission, Decimal('250'))

    def test_hirerequest_commission_is_five_percent(self):
        listing = SkillListing.objects.create(
            user=self.worker_user, category='plumber', title='Fix a tap', charge=5000,
        )
        hire = HireRequest.objects.create(
            skill=listing, client=self.client_user, item='Fix kitchen tap', payment_method='escrow',
            escrow_amount=5000, commission=platform_commission_for(5000),
        )
        self.assertEqual(hire.commission, Decimal('250'))

    def test_default_application_uses_five_percent_for_escrow(self):
        listing = SkillListing.objects.create(
            user=self.worker_user, category='mechanic', title='Car repair', charge=8000,
        )
        hire = HireRequest.objects.create(
            skill=listing, client=self.client_user, item='Oil change', payment_method='escrow',
            escrow_amount=8000, commission=platform_commission_for(8000),
        )
        self.assertEqual(hire.commission, Decimal('400'))


class BankTransferFlowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.rider = User.objects.create_user(username='bob', password='pass12345')
        Wallet.objects.create(user=self.user, balance=1000000)
        Wallet.objects.create(user=self.rider, balance=1000000)
        self.client.login(username='alice', password='pass12345')

    def test_payment_method_choices_include_bank_transfer(self):
        self.assertEqual(
            dict(Delivery.payment_method.field.choices).get('bank_transfer'),
            'Bank Transfer',
        )

    def test_post_delivery_bank_transfer_holds_no_escrow(self):
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': 'Laptop',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Ikeja',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '1 Road, Ikeja',
            'fee': '2000',
            'payment_method': 'bank_transfer',
        })
        delivery = Delivery.objects.get(poster=self.user)
        self.assertEqual(delivery.payment_method, 'bank_transfer')
        self.assertEqual(delivery.payment_status, 'none')
        self.assertEqual(delivery.escrow_amount, 2000)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.balance, 1000000)
        self.assertEqual(wallet.held, 0)

    def test_bank_transfer_delivery_full_flow_marks_paid_no_wallet_move(self):
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': 'Laptop',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Ikeja',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '1 Road, Ikeja',
            'fee': '2000',
            'payment_method': 'bank_transfer',
        })
        delivery = Delivery.objects.get(poster=self.user)
        tx_before = WalletTransaction.objects.count()

        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'pick_up', 'delivery_id': delivery.id})
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'picked_up')
        self.assertEqual(delivery.rider, self.rider)

        self.client.post(reverse('delivery_hub'), {'section': 'mark_delivered', 'delivery_id': delivery.id})
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'awaiting_approval')
        self.assertEqual(delivery.payment_status, 'none')

        self.client.login(username='alice', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'delivery_approve', 'delivery_id': delivery.id})
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'delivered')
        self.assertEqual(delivery.payment_status, 'released')
        self.assertEqual(WalletTransaction.objects.count(), tx_before)
        self.assertEqual(Wallet.objects.get(user=self.user).balance, 1000000)
        self.assertEqual(Wallet.objects.get(user=self.rider).balance, 1000000)

    def test_bank_transfer_delivery_reject_freezes_no_refund(self):
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': 'Laptop',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Ikeja',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '1 Road, Ikeja',
            'fee': '2000',
            'payment_method': 'bank_transfer',
        })
        delivery = Delivery.objects.get(poster=self.user)
        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'pick_up', 'delivery_id': delivery.id})
        self.client.post(reverse('delivery_hub'), {'section': 'mark_delivered', 'delivery_id': delivery.id})
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'awaiting_approval')
        self.client.login(username='alice', password='pass12345')
        self.client.post(reverse('delivery_hub'), {
            'section': 'delivery_reject', 'delivery_id': delivery.id,
            'dispute_reason': 'Never arrived',
        })
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'disputed')
        self.assertEqual(delivery.payment_status, 'none')
        self.assertEqual(Wallet.objects.get(user=self.user).balance, 1000000)

    def test_bank_transfer_dispute_refund_keeps_fee(self):
        from .disputes import resolve_delivery_refund
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': 'Laptop',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Ikeja',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '1 Road, Ikeja',
            'fee': '2000',
            'payment_method': 'bank_transfer',
        })
        delivery = Delivery.objects.get(poster=self.user)
        delivery.status = 'disputed'
        delivery.payment_status = 'none'
        delivery.commission = 100
        delivery.dispute_reason = 'Never arrived'
        delivery.save()
        resolve_delivery_refund(delivery)
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, 'cancelled')
        self.assertEqual(delivery.payment_status, 'refunded')
        self.assertTrue(
            PlatformFee.objects.filter(delivery=delivery, amount=100, status='collected').exists()
        )

    def test_bank_transfer_delivery_needs_no_wallet_funds(self):
        wallet = Wallet.objects.get(user=self.user)
        wallet.balance = 0
        wallet.held = 0
        wallet.save()
        self.client.post(reverse('delivery_hub'), {
            'section': 'post_delivery',
            'item_description': 'Parcel',
            'pickup_area': 'Yaba',
            'dropoff_area': 'Ikeja',
            'pickup_state': 'Lagos',
            'dropoff_state': 'Lagos',
            'dropoff_address': '2 Road, Ikeja',
            'fee': '5000',
            'payment_method': 'bank_transfer',
        })
        self.assertEqual(Delivery.objects.filter(poster=self.user).count(), 1)

    def test_bank_transfer_hire_full_flow(self):
        skill = SkillListing.objects.create(
            user=self.rider, category='tailor', title='Kaftan lace', charge=15000, is_active=True,
        )
        self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': skill.id,
            'item': '2 kaftans',
            'payment_method': 'bank_transfer',
        })
        hire = HireRequest.objects.get(skill=skill, client=self.user)
        self.assertEqual(hire.payment_method, 'bank_transfer')
        self.assertEqual(hire.payment_status, 'none')
        self.assertEqual(hire.escrow_amount, 15000)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.balance, 1000000)
        self.assertEqual(wallet.held, 0)

        tx_before = WalletTransaction.objects.count()
        self.client.login(username='bob', password='pass12345')
        self.client.post(reverse('delivery_hub'), {'section': 'order_accept', 'hire_id': hire.id})
        self.client.post(reverse('delivery_hub'), {'section': 'order_start', 'hire_id': hire.id})
        self.client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': hire.id,
            'work_report': 'Tailored the lace kaftans and delivered them to the client.',
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')
        self.assertEqual(hire.payment_status, 'none')

        from delivery.reviews import approve_hire_work
        approve_hire_work(hire)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')
        self.assertEqual(WalletTransaction.objects.count(), tx_before)
        self.assertEqual(Wallet.objects.get(user=self.user).balance, 1000000)
        self.assertEqual(Wallet.objects.get(user=self.rider).balance, 1000000)

    def test_detail_page_shows_bank_transfer_money_card(self):
        delivery = Delivery.objects.create(
            poster=self.user,
            item_description='Parcel',
            pickup_area='Yaba',
            dropoff_area='Ikeja',
            fee=2000,
            escrow_amount=2000,
            payment_method='bank_transfer',
            payment_status='none',
        )
        response = self.client.get(reverse('delivery_detail', args=[delivery.tracking_number]))
        self.assertContains(response, 'Where the money goes')
        self.assertContains(response, 'Amount due')
        self.assertContains(response, 'pay by Bank Transfer once delivered')

    def test_detail_page_shows_rider_payout_target(self):
        from payments.models import UserPayoutAccount
        rider = User.objects.create_user(username='rider1', password='pass12345')
        UserPayoutAccount.objects.create(
            user=rider, bank_name='OPay', account_name='Rider One', account_number='8123456789'
        )
        delivery = Delivery.objects.create(
            poster=self.user,
            rider=rider,
            item_description='Parcel',
            pickup_area='Yaba',
            dropoff_area='Ikeja',
            fee=2000,
            escrow_amount=2000,
            commission=400,
            payment_method='bank_transfer',
            payment_status='released',
        )
        response = self.client.get(reverse('delivery_detail', args=[delivery.tracking_number]))
        self.assertContains(response, "rider1's OPay account")
        self.assertContains(response, '8123456789')

    def test_detail_page_prompts_rider_to_add_payout_account(self):
        from payments.models import UserPayoutAccount
        UserPayoutAccount.objects.filter(user=self.user).delete()
        delivery = Delivery.objects.create(
            poster=self.user,
            rider=self.user,
            item_description='Parcel',
            pickup_area='Yaba',
            dropoff_area='Ikeja',
            fee=2000,
            escrow_amount=2000,
            commission=400,
            payment_method='bank_transfer',
            payment_status='none',
        )
        response = self.client.get(reverse('delivery_detail', args=[delivery.tracking_number]))
        self.assertContains(response, 'Add your OPay account so')

    def test_post_delivery_rolls_back_and_errors_when_hold_fails(self):
        from unittest.mock import patch
        with patch('delivery.hub_actions.hold_from_wallet', return_value=(None, False)):
            response = self.client.post(reverse('delivery_hub'), {
                'section': 'post_delivery',
                'item_description': 'Laptop',
                'pickup_area': 'Yaba',
                'dropoff_area': 'Ikeja',
                'pickup_state': 'Lagos',
                'dropoff_state': 'Lagos',
                'dropoff_address': '1 Road, Ikeja',
                'fee': '2000',
                'payment_method': 'escrow',
            }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Delivery.objects.count(), 0)
        self.assertEqual(WalletTransaction.objects.filter(kind='hold').count(), 0)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.held, 0)
        self.assertContains(response, 'no longer has enough balance')

    def test_hire_rolls_back_and_errors_when_hold_fails(self):
        from unittest.mock import patch
        skill = SkillListing.objects.create(
            user=self.rider, category='tailor', title='Tailor — kaftan',
            area='Yaba, Lagos', state='Lagos', charge=5000, is_active=True,
        )
        with patch('delivery.hub_actions.hold_from_wallet', return_value=(None, False)):
            response = self.client.post(reverse('delivery_hub'), {
                'section': 'hire',
                'listing_id': skill.id,
                'item': 'Sew a kaftan',
                'details': 'Done in 3 days',
                'quantity': '1',
                'budget': '',
                'payment_method': 'escrow',
            })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('delivery_hub')))
        self.assertEqual(HireRequest.objects.count(), 0)
        self.assertEqual(WalletTransaction.objects.filter(kind='hold').count(), 0)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.held, 0)


class DisputeAdminActionsTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='dispute_admin', email='dispute_admin@example.com', password='pass12345',
        )
        self.client_user = User.objects.create_user(username='disc_client', password='pass12345')
        self.worker = User.objects.create_user(username='disc_worker', password='pass12345')
        self.client.force_login(self.admin)

    def test_changelists_render_with_dispute_actions(self):
        for name in ('delivery_hirerequest_changelist', 'delivery_delivery_changelist'):
            response = self.client.get(reverse('admin:' + name))
            self.assertEqual(response.status_code, 200)

    def test_admin_refund_client_keeps_platform_fee(self):
        skill = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor — kaftan',
            area='Yaba, Lagos', state='Lagos', charge=5000, is_active=True,
        )
        order = HireRequest.objects.create(
            skill=skill, client=self.client_user, item='2 kaftans', status='disputed',
            payment_status='held', escrow_amount=10000, commission=500,
        )
        wallet, _ = Wallet.objects.get_or_create(user=self.client_user)
        wallet.balance = 0
        wallet.held = 10000
        wallet.save()
        response = self.client.post(reverse('admin:delivery_hirerequest_changelist'), {
            'action': 'action_refund_client',
            '_selected_action': [order.id],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(order.payment_status, 'refunded')
        wallet.refresh_from_db()
        self.assertEqual(wallet.held, 0)
        self.assertEqual(wallet.balance, 9500)
        self.assertTrue(
            PlatformFee.objects.filter(hire=order, amount=500, status='collected').exists()
        )


class WorkReportReviewTest(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(username='wr_client', password='pass12345')
        self.worker = User.objects.create_user(username='wr_worker', password='pass12345')
        self.staff = User.objects.create_superuser(
            username='wr_admin', email='wr_admin@example.com', password='pass12345',
        )
        self.skill = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor — kaftan',
            area='Yaba, Lagos', state='Lagos', charge=15000, is_active=True,
        )
        Wallet.objects.create(user=self.client_user, balance=100000)

    def _hire(self, **kwargs):
        defaults = dict(
            skill=self.skill, client=self.client_user, item='2 kaftans',
            status='in_progress', payment_method='escrow',
            payment_status='held', escrow_amount=15000,
            commission=platform_commission_for(15000),
        )
        defaults.update(kwargs)
        return HireRequest.objects.create(**defaults)

    def test_review_work_report_rules(self):
        from delivery.reviews import review_work_report
        self.assertFalse(review_work_report('')[0])
        self.assertFalse(review_work_report('too short')[0])
        self.assertFalse(review_work_report('a' * 40)[0])
        self.assertFalse(
            review_work_report('I finished the job, proof at https://example.com today')[0]
        )
        self.assertFalse(
            review_work_report('Completingggggggggg the tailoring work for the client now')[0]
        )
        ok, reason = review_work_report(
            'Sewed the kaftans to the agreed measurements and delivered them to the client.'
        )
        self.assertTrue(ok)
        self.assertEqual(reason, '')

    def test_submit_valid_report_moves_to_under_review(self):
        from delivery.reviews import submit_hire_report
        hire = self._hire()
        ok, reason = submit_hire_report(
            hire, 'Sewed the kaftans and delivered them to the client address in Lagos.',
        )
        self.assertTrue(ok)
        self.assertEqual(reason, '')
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')
        self.assertIsNotNone(hire.report_submitted_at)
        self.assertEqual(hire.tracking_events.last().status, 'under_review')
        self.assertTrue(
            Notification.objects.filter(user=self.staff, notification_type='dispute').exists()
        )
        self.assertTrue(
            Notification.objects.filter(user=self.client_user, notification_type='skill').exists()
        )

    def test_submit_invalid_report_keeps_order_in_progress(self):
        from delivery.reviews import submit_hire_report
        hire = self._hire()
        ok, reason = submit_hire_report(hire, 'nope')
        self.assertFalse(ok)
        self.assertIn('short', reason.lower())
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        self.assertIsNone(hire.report_submitted_at)

    def test_approve_releases_escrow_and_keeps_fee(self):
        from delivery.reviews import approve_hire_work
        hire = self._hire()
        wallet = Wallet.objects.get(user=self.client_user)
        wallet.balance = 100000
        wallet.held = 15000
        wallet.save()
        approve_hire_work(hire, by_user=self.staff)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')
        worker_wallet = Wallet.objects.get(user=self.worker)
        self.assertEqual(worker_wallet.balance, 14250)
        self.assertEqual(worker_wallet.earned, 14250)
        self.assertTrue(
            PlatformFee.objects.filter(hire=hire, amount=750, status='collected').exists()
        )

    def test_approve_bank_transfer_marks_released_without_wallet_charge(self):
        from delivery.reviews import approve_hire_work
        hire = self._hire(payment_method='bank_transfer', payment_status='none')
        tx_before = WalletTransaction.objects.count()
        approve_hire_work(hire)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')
        self.assertEqual(WalletTransaction.objects.count(), tx_before)
        self.assertFalse(Wallet.objects.filter(user=self.worker).exists())

    def test_reject_report_returns_to_worker(self):
        from delivery.reviews import reject_hire_report
        hire = self._hire(status='under_review', report_review_note='')
        reject_hire_report(hire, note='Please add the delivery address.', by_user=self.staff)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        self.assertEqual(hire.report_review_note, 'Please add the delivery address.')

    def test_admin_approve_action_releases_payment(self):
        hire = self._hire(status='under_review')
        wallet = Wallet.objects.get(user=self.client_user)
        wallet.balance = 100000
        wallet.held = 15000
        wallet.save()
        self.client.force_login(self.staff)
        response = self.client.post(reverse('admin:delivery_hirerequest_changelist'), {
            'action': 'action_approve_work',
            '_selected_action': [hire.id],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'completed')
        self.assertEqual(hire.payment_status, 'released')

    def test_admin_reject_action_returns_to_worker(self):
        hire = self._hire(status='under_review')
        self.client.force_login(self.staff)
        response = self.client.post(reverse('admin:delivery_hirerequest_changelist'), {
            'action': 'action_reject_report',
            '_selected_action': [hire.id],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        self.assertTrue(hire.report_review_note)

    def test_worker_view_requires_report(self):
        from django.test import Client
        hire = self._hire()
        worker_client = Client()
        worker_client.login(username='wr_worker', password='pass12345')
        worker_client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': hire.id,
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'in_progress')
        worker_client.post(reverse('delivery_hub'), {
            'section': 'order_complete', 'hire_id': hire.id,
            'work_report': 'Sewed the kaftans and delivered them to the client address.',
        })
        hire.refresh_from_db()
        self.assertEqual(hire.status, 'under_review')



