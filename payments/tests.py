from decimal import Decimal
import json
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.urls import reverse

from delivery.models import HireRequest, SkillListing
from delivery.helpers import platform_commission_for
from wallet.models import Wallet

from .models import FlutterwavePayment, PayoutAccount, UserPayoutAccount, Subscription
from .context_processors import payout_account
from .services.flutterwave import process_charge_completed, dispatch_worker_payout


class DummyRequest:
    pass


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload

    def ok(self):
        return self.status_code < 400


def _make_order(user, worker, charge=Decimal('10000'), method='flutterwave'):
    listing = SkillListing.objects.create(
        user=worker, category='tailor', title='Tailor kaftan',
        area='Yaba', state='lagos', charge=charge, is_active=True,
    )
    return listing, HireRequest.objects.create(
        skill=listing,
        client=user,
        item='2 kaftans',
        payment_method=method,
        escrow_amount=charge,
        commission=platform_commission_for(charge),
        payment_status='none',
    )


@override_settings(FLW_SECRET_KEY='sk-test-secret')
class FlutterwaveFlowTest(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.worker = User.objects.create_user(username='worker', password='pass123')
        self.user = User.objects.create_user(username='client', password='pass123')
        self.client.login(username='client', password='pass123')
        self.listing, self.hire = _make_order(self.user, self.worker)

    @mock.patch('payments.services.flutterwave.requests.post')
    def test_pay_view_redirects_to_checkout(self, mock_post):
        mock_post.return_value = FakeResponse({
            'status': 'success',
            'message': 'Checkout initialization successful',
            'data': {'link': 'https://checkout.flutterwave.com/flyer/abc123', 'id': 444},
        })
        response = self.client.get(reverse('flutterwave_pay', args=[self.hire.id]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, 'https://checkout.flutterwave.com/flyer/abc123')
        payment = FlutterwavePayment.objects.get(hire=self.hire)
        self.assertEqual(payment.status, 'pending')
        self.assertEqual(payment.amount, Decimal('10000.00'))
        self.assertTrue(payment.tx_ref.startswith('FT-'))

    @override_settings(FLW_SECRET_KEY='')
    @mock.patch('payments.services.flutterwave.requests.post')
    def test_pay_view_gateway_error_is_graceful(self, mock_post):
        from payments.services.flutterwave import FlutterwaveError
        mock_post.side_effect = FlutterwaveError('Flutterwave is not configured yet. Set your FLW_SECRET_KEY.')
        response = self.client.get(reverse('flutterwave_pay', args=[self.hire.id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            FlutterwavePayment.objects.filter(hire=self.hire, status='success').exists()
        )

    @mock.patch('payments.services.flutterwave.requests.get')
    @mock.patch('payments.services.flutterwave.requests.post')
    def test_callback_verifies_and_holds(self, mock_post, mock_get):
        # Set up the payment first via initialize_checkout
        mock_post.return_value = FakeResponse({
            'status': 'success', 'data': {'link': 'https://checkout.flutterwave.com/flyer/x', 'id': 444},
        })
        self.client.get(reverse('flutterwave_pay', args=[self.hire.id]))
        payment = FlutterwavePayment.objects.get(hire=self.hire)
        mock_get.return_value = FakeResponse({
            'status': 'success',
            'data': {'id': 777, 'status': 'successful', 'amount': 10000, 'currency': 'NGN', 'payment_type': 'card'},
        })
        response = self.client.get(reverse('flutterwave_callback'), {
            'tx_ref': payment.tx_ref,
            'status': 'successful',
            'transaction_id': 777,
        })
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'success')
        self.assertEqual(payment.fwtxn_id, '777')
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.payment_status, 'held')
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.held, Decimal('10000.00'))
        self.assertEqual(wallet.balance, Decimal('0.00'))
        self.assertEqual(response.status_code, 302)

    def test_process_charge_completed_idempotent(self):
        payment = FlutterwavePayment.objects.create(
            user=self.user, hire=self.hire, tx_ref='FT-1-AAAABBBB',
            amount=Decimal('10000.00'), status='pending',
        )
        data = {'id': 1, 'status': 'successful', 'amount': 10000, 'currency': 'NGN'}
        process_charge_completed(payment, data)
        process_charge_completed(payment, data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'success')
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.payment_status, 'held')
        wallet = Wallet.objects.get(user=self.user)
        self.assertTrue(wallet.held, Decimal('10000.00'))

    def test_process_charge_completed_wrong_amount_fails(self):
        payment = FlutterwavePayment.objects.create(
            user=self.user, hire=self.hire, tx_ref='FT-1-CCCCDDDD',
            amount=Decimal('10000.00'), status='pending',
        )
        data = {'id': 1, 'status': 'successful', 'amount': 9999, 'currency': 'NGN'}
        process_charge_completed(payment, data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'failed')
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.payment_status, 'none')

    @override_settings(FLW_WEBHOOK_HASH='flw-secret')
    @mock.patch('payments.services.flutterwave.requests.get')
    @mock.patch('payments.services.flutterwave.requests.post')
    def test_webhook_confirms_charge(self, mock_post, mock_get):
        mock_post.return_value = FakeResponse({
            'status': 'success', 'data': {'link': 'https://checkout.flutterwave.com/flyer/w', 'id': 555},
        })
        self.client.get(reverse('flutterwave_pay', args=[self.hire.id]))
        payment = FlutterwavePayment.objects.get(hire=self.hire)
        payload = {
            'event': 'charge.completed',
            'data': {
                'id': 888, 'tx_ref': payment.tx_ref,
                'amount': 10000, 'currency': 'NGN',
                'status': 'successful', 'payment_type': 'debit_ng_card',
            },
        }
        mock_get.return_value = FakeResponse({
            'status': 'success',
            'data': {
                'id': 888, 'tx_ref': payment.tx_ref,
                'amount': 10000, 'currency': 'NGN',
                'status': 'successful', 'payment_type': 'debit_ng_card',
            },
        })
        response = self.client.post(
            reverse('flutterwave_webhook'),
            data=json.dumps(payload), content_type='application/json',
            HTTP_VERIF_HASH='flw-secret',
        )
        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'success')
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.payment_status, 'held')

    @override_settings(FLW_WEBHOOK_HASH='flw-secret')
    def test_webhook_bad_hash_rejected(self):
        self.hire.payment_status = 'none'
        self.hire.save()
        payload = {'event': 'charge.completed', 'data': {'tx_ref': 'nope'}}
        response = self.client.post(
            reverse('flutterwave_webhook'),
            data=json.dumps(payload), content_type='application/json',
            HTTP_VERIF_HASH='wrong',
        )
        self.assertEqual(response.status_code, 403)

    def test_process_charge_completed_rejects_mismatched_tx_ref(self):
        payment = FlutterwavePayment.objects.create(
            user=self.user, hire=self.hire, tx_ref='FT-1-MISMATCH',
            amount=Decimal('10000.00'), status='pending',
        )
        data = {
            'id': 9, 'tx_ref': 'FT-1-OTHER', 'status': 'successful',
            'amount': 10000, 'currency': 'NGN',
        }
        process_charge_completed(payment, data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'failed')
        self.hire.refresh_from_db()
        self.assertEqual(self.hire.payment_status, 'none')


@override_settings(FLW_SECRET_KEY='sk-test-secret')
class WorkerPayoutTest(TestCase):
    def setUp(self):
        cache.clear()
        self.worker = User.objects.create_user(username='worker', password='pass123')
        self.user = User.objects.create_user(username='client', password='pass123')
        self.listing, self.hire = _make_order(self.user, self.worker)
        self.hire.payment_status = 'held'
        self.hire.save()

    def _payment(self):
        return FlutterwavePayment.objects.create(
            user=self.user, hire=self.hire, tx_ref='FT-1-PAYOUT00',
            amount=Decimal('10000.00'), fwtxn_id='101', status='success',
        )

    @mock.patch('payments.services.flutterwave.requests.get')
    @mock.patch('payments.services.flutterwave.requests.post')
    def test_transfer_is_net_after_fee(self, mock_post, mock_get):
        UserPayoutAccount.objects.create(
            user=self.worker, bank_name='OPay', account_name='Chinedu', account_number='8100000000',
        )
        mock_get.return_value = FakeResponse({
            'status': 'success',
            'data': [{'code': '100033', 'name': 'OPay Digital Services Ltd'}],
        })
        mock_post.return_value = FakeResponse({
            'status': 'success', 'data': {'id': 999, 'status': 'NEW'},
        })
        payment = self._payment()
        _, status = dispatch_worker_payout(self.hire)
        payment.refresh_from_db()
        self.assertEqual(status, 'completed')
        self.assertEqual(payment.transfer_status, 'completed')
        self.assertEqual(payment.transfer_amount, Decimal('9500.00'))
        self.assertTrue(payment.transfer_ref.startswith('FTX-'))
        call = mock_post.call_args
        self.assertTrue(call.args[0].endswith('/transfers'))
        self.assertEqual(call.kwargs['json']['amount'], 9500)
        self.assertEqual(call.kwargs['json']['account_number'], '8100000000')
        self.assertEqual(call.kwargs['json']['account_bank'], '100033')

    def test_no_payout_account_is_pending(self):
        payment = self._payment()
        _, status = dispatch_worker_payout(self.hire)
        payment.refresh_from_db()
        self.assertEqual(status, 'pending')
        self.assertEqual(payment.transfer_status, 'pending')

    @mock.patch('payments.services.flutterwave.requests.get')
    @mock.patch('payments.services.flutterwave.requests.post')
    def test_transfer_respects_zero_fee_order(self, mock_post, mock_get):
        self.hire.commission = Decimal('0')
        self.hire.escrow_amount = Decimal('9500')
        self.hire.save()
        payment = self._payment()
        payment.amount = Decimal('9500.00')
        payment.save()
        UserPayoutAccount.objects.create(
            user=self.worker, bank_name='OPay', account_name='Chinedu', account_number='8100000000',
        )
        mock_get.return_value = FakeResponse({
            'status': 'success', 'data': [{'code': '100033', 'name': 'OPay Digital Services Ltd'}],
        })
        mock_post.return_value = FakeResponse({'status': 'success', 'data': {'id': 100, 'status': 'NEW'}})
        _, status = dispatch_worker_payout(self.hire)
        self.assertEqual(status, 'completed')
        self.assertEqual(mock_post.call_args.kwargs['json']['amount'], 9500)


class GiftOrderTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.worker = User.objects.create_user(username='worker', password='pass123')
        self.user = User.objects.create_user(username='client', password='pass123')
        self.client.login(username='client', password='pass123')

    def test_place_gift_order_with_flutterwave(self):
        listing = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor kaftan',
            area='Yaba', state='lagos', charge=Decimal('10000'), is_active=True,
        )
        response = self.client.post(reverse('delivery_hub'), {
            'section': 'hire',
            'listing_id': listing.id,
            'item': '2 kaftans for mama',
            'payment_method': 'flutterwave',
            'is_gift': '1',
            'recipient_name': 'Mama Ada',
            'recipient_phone': '08030000000',
            'recipient_relation': 'my mum',
            'recipient_address': 'Ikeja, Lagos',
            'client_lat': '6.5244',
            'client_lng': '3.3792',
        })
        self.assertEqual(response.status_code, 302)
        hire = HireRequest.objects.get(client=self.user)
        self.assertEqual(hire.payment_method, 'flutterwave')
        self.assertEqual(hire.payment_status, 'none')
        self.assertEqual(hire.recipient_name, 'Mama Ada')
        self.assertEqual(hire.recipient_phone, '08030000000')
        self.assertEqual(hire.recipient_relation, 'my mum')
        self.assertEqual(hire.recipient_address, 'Ikeja, Lagos')
        self.assertFalse(hire.client_share_location)
        self.assertIn(reverse('flutterwave_pay', args=[hire.id]), response.url)

    def test_gift_order_skips_buyer_location(self):
        listing = SkillListing.objects.create(
            user=self.worker, category='tailor', title='Tailor',
            area='Yaba', state='lagos', charge=Decimal('10000'), is_active=True,
        )
        self.client.post(reverse('delivery_hub'), {
            'section': 'hire', 'listing_id': listing.id, 'item': 'dress',
            'payment_method': 'bank_transfer',
            'is_gift': '1',
            'recipient_relation': 'my sister',
            'recipient_name': 'Ngozi',
        })
        hire = HireRequest.objects.get(client=self.user)
        self.assertFalse(hire.client_share_location)
        self.assertEqual(hire.recipient_name, 'Ngozi')


class PayoutAccountTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.client.login(username='testuser', password='pass123')

    def test_only_one_active_account(self):
        a1 = PayoutAccount.objects.create(bank_name='Zenith', account_name='FinanTrace', account_number='1111111111', is_active=True)
        a2 = PayoutAccount.objects.create(bank_name='GTBank', account_name='FinanTrace Ltd', account_number='2222222222', is_active=True)
        a1.refresh_from_db()
        self.assertFalse(a1.is_active)
        self.assertEqual(PayoutAccount.active().pk, a2.pk)

    def test_active_returns_none_when_unconfigured(self):
        PayoutAccount.objects.create(bank_name='Zenith', account_name='FinanTrace', account_number='1111111111')
        self.assertEqual(PayoutAccount.active(), None)

    def test_context_processor_exposes_active_account(self):
        PayoutAccount.objects.create(bank_name='Access', account_name='FinanTrace', account_number='3333333333', is_active=True)
        ctx = payout_account(DummyRequest())
        self.assertEqual(ctx['PAYOUT_ACCOUNT'].bank_name, 'Access')

    def test_context_processor_empty_when_none(self):
        ctx = payout_account(DummyRequest())
        self.assertFalse(ctx['PAYOUT_ACCOUNT'])

    def test_str(self):
        acc = PayoutAccount.objects.create(bank_name='Zenith', account_name='FinanTrace', account_number='1111111111')
        self.assertIn('Zenith', str(acc))
        self.assertIn('1111111111', str(acc))


class SubscriptionModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")

    def test_free_subscription_defaults(self):
        sub = Subscription.objects.create(user=self.user)
        self.assertEqual(sub.plan, 'free')
        self.assertFalse(sub.is_active)

    def test_subscription_str(self):
        sub = Subscription.objects.create(user=self.user, plan='startup', is_active=True)
        self.assertEqual(str(sub), "testuser - startup")


class UserPayoutAccountTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='pass123')

    def test_create_and_str(self):
        acc = UserPayoutAccount.objects.create(
            user=self.user, bank_name='OPay', account_name='Chinedu Okafor', account_number='8100000000'
        )
        self.assertIn('Chinedu Okafor', str(acc))
        self.assertIn('8100000000', str(acc))
        self.assertEqual(self.user.payout_account, acc)

    def test_one_per_user(self):
        UserPayoutAccount.objects.create(user=self.user, bank_name='OPay', account_name='A', account_number='1111111111')
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            UserPayoutAccount.objects.create(user=self.user, bank_name='OPay', account_name='B', account_number='2222222222')


class WalletPayoutAccountViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='pass123')
        self.client.login(username='testuser', password='pass123')

    def test_save_payout_account(self):
        response = self.client.post(reverse('wallet'), {
            'bank_name': 'OPay', 'account_name': 'Ngozi Eze', 'account_number': '8123456789',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        acc = UserPayoutAccount.objects.get(user=self.user)
        self.assertEqual(acc.bank_name, 'OPay')
        self.assertEqual(acc.account_number, '8123456789')
        self.assertContains(response, '8123456789')

    def test_update_payout_account(self):
        UserPayoutAccount.objects.create(user=self.user, bank_name='OPay', account_name='Old', account_number='1000000000')
        self.client.post(reverse('wallet'), {
            'bank_name': 'OPay', 'account_name': 'New', 'account_number': '8123999999',
        })
        acc = UserPayoutAccount.objects.get(user=self.user)
        self.assertEqual(acc.account_name, 'New')
        self.assertEqual(acc.account_number, '8123999999')

    def test_invalid_account_number_rejected(self):
        response = self.client.post(reverse('wallet'), {
            'bank_name': 'OPay', 'account_name': 'Ngozi Eze', 'account_number': '123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserPayoutAccount.objects.filter(user=self.user).exists())
        self.assertContains(response, '10–11 digit')

    def test_wallet_page_renders_form(self):
        response = self.client.get(reverse('wallet'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Receive Payouts')

    def test_delete_payout_account(self):
        """Deleting the account lets the reverse relation resolve to None again (fresh instances)."""
        UserPayoutAccount.objects.create(user=self.user, bank_name='OPay', account_name='A', account_number='1111111111')
        self.user.payout_account.delete()
        fresh = User.objects.get(username='testuser')
        self.assertIsNone(getattr(fresh, 'payout_account', None))


class ManageSubscriptionViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='pass123')
        self.client.login(username='testuser', password='pass123')

    def test_manage_page_renders(self):
        response = self.client.get(reverse('manage_subscription'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'payments/manage.html')

    def test_cancel_get_redirects(self):
        response = self.client.get(reverse('cancel_subscription'))
        self.assertRedirects(response, reverse('manage_subscription'))

    def test_cancel_no_active_subscription(self):
        response = self.client.post(reverse('cancel_subscription'))
        self.assertRedirects(response, reverse('manage_subscription'))

    def test_cancel_active_subscription(self):
        sub = Subscription.objects.create(
            user=self.user, plan='startup', is_active=True,
        )
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])

        response = self.client.post(reverse('cancel_subscription'))
        self.assertRedirects(response, reverse('manage_subscription'))

        sub.refresh_from_db()
        self.assertFalse(sub.is_active)
        self.assertEqual(sub.plan, 'free')

        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.subscription_status, 'free')