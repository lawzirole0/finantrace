from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Wallet, WalletTransaction
from .services import fund_wallet, hold_from_wallet, refund_escrow, release_escrow


class WalletViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='wally', password='pass12345')
        self.client.login(username='wally', password='pass12345')

    def test_wallet_page_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('wallet'))
        self.assertEqual(response.status_code, 302)

    def test_wallet_page_renders_balances(self):
        Wallet.objects.create(user=self.user, balance=25000, held=5000)
        response = self.client.get(reverse('wallet'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '₦25,000.00')
        self.assertContains(response, '₦5,000.00')

    def test_wallet_page_shows_manual_funding_notice(self):
        response = self.client.get(reverse('wallet'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Wallet funding is done manually')

    def test_fund_wallet_creates_wallet(self):
        wallet = fund_wallet(self.user, 10000)
        self.assertEqual(wallet.balance, 10000)
        self.assertEqual(WalletTransaction.objects.filter(kind='topup').count(), 1)


class WalletServiceTest(TestCase):
    def setUp(self):
        self.payer = User.objects.create_user(username='payer', password='pass12345')
        self.payee = User.objects.create_user(username='payee', password='pass12345')

    def test_hold_moves_money_to_escrow(self):
        fund_wallet(self.payer, 10000)
        wallet, ok = hold_from_wallet(self.payer, 3000, note='Test hold')
        self.assertTrue(ok)
        wallet.refresh_from_db()
        self.assertEqual(wallet.balance, 7000)
        self.assertEqual(wallet.held, 3000)

    def test_hold_fails_without_balance(self):
        wallet, ok = hold_from_wallet(self.payer, 3000)
        self.assertFalse(ok)
        self.assertEqual(wallet.held, 0)

    def test_release_pays_payee(self):
        fund_wallet(self.payer, 10000)
        hold_from_wallet(self.payer, 3000)
        release_escrow(self.payer, self.payee, 3000, note='Test release')
        payer_wallet = Wallet.objects.get(user=self.payer)
        payee_wallet = Wallet.objects.get(user=self.payee)
        self.assertEqual(payer_wallet.held, 0)
        self.assertEqual(payer_wallet.spent, 3000)
        self.assertEqual(payee_wallet.balance, 3000)
        self.assertEqual(payee_wallet.earned, 3000)

    def test_refund_returns_money(self):
        fund_wallet(self.payer, 10000)
        hold_from_wallet(self.payer, 3000)
        refund_escrow(self.payer, 3000, note='Test refund')
        wallet = Wallet.objects.get(user=self.payer)
        self.assertEqual(wallet.balance, 10000)
        self.assertEqual(wallet.held, 0)

    def test_hold_creates_debit_record(self):
        fund_wallet(self.payer, 10000)
        hold_from_wallet(self.payer, 3000, note='Test hold')
        txn = WalletTransaction.objects.filter(kind='hold').first()
        self.assertEqual(txn.direction, 'debit')
        self.assertEqual(txn.balance_after, 7000)
        self.assertEqual(txn.held_after, 3000)

    def test_release_records_both_wallets(self):
        fund_wallet(self.payer, 10000)
        hold_from_wallet(self.payer, 3000)
        release_escrow(self.payer, self.payee, 3000, note='Test release')
        debit = WalletTransaction.objects.filter(wallet__user=self.payer, kind='release').first()
        credit = WalletTransaction.objects.filter(wallet__user=self.payee, kind='release').first()
        self.assertEqual(debit.direction, 'debit')
        self.assertEqual(credit.direction, 'credit')
        self.assertEqual(credit.balance_after, 3000)
