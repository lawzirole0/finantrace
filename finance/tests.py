from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from decimal import Decimal
from .models import Transaction
from .services.calculator import get_cash_flow_summary


class TransactionModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")

    def test_create_transaction(self):
        t = Transaction.objects.create(
            user=self.user,
            date='2024-01-15',
            vendor='Test Vendor',
            amount=Decimal('500.00'),
            transaction_type='income',
        )
        self.assertIn("Test Vendor -", str(t))
        self.assertIn("500.00", str(t))
        self.assertEqual(t.status, 'pending')

    def test_transaction_ordering(self):
        Transaction.objects.create(user=self.user, date='2024-01-10', vendor='A', amount=1, transaction_type='income')
        Transaction.objects.create(user=self.user, date='2024-01-20', vendor='B', amount=2, transaction_type='income')
        qs = Transaction.objects.all()
        self.assertEqual(qs.first().vendor, 'B')
        self.assertEqual(qs.last().vendor, 'A')


class CalculatorServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")

    def _make_tx(self, amount, tx_type, status='pending'):
        return Transaction.objects.create(
            user=self.user, date='2024-01-15', vendor='V',
            amount=Decimal(str(amount)), transaction_type=tx_type, status=status,
        )

    def test_cash_flow_summary(self):
        self._make_tx(1000, 'income', 'matched')
        self._make_tx(500, 'income', 'matched')
        self._make_tx(300, 'expense', 'matched')
        self._make_tx(50, 'expense', 'discrepancy')

        summary = get_cash_flow_summary(self.user)

        self.assertEqual(summary['total_income'], Decimal('1500'))
        self.assertEqual(summary['total_expenses'], Decimal('350'))
        self.assertEqual(summary['net_profit'], Decimal('1150'))
        self.assertEqual(summary['matched_count'], 3)
        self.assertEqual(summary['discrepancy_count'], 1)
        self.assertEqual(summary['accuracy'], 75.0)

    def test_empty_transactions(self):
        summary = get_cash_flow_summary(self.user)
        self.assertEqual(summary['total_income'], 0)
        self.assertEqual(summary['accuracy'], 100)


class FinanceViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])
        self.client.login(username='testuser', password='pass123')

    def test_finance_overview_get(self):
        response = self.client.get(reverse('finance'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'finance/overview.html')

    def test_finance_overview_shows_transactions(self):
        Transaction.objects.create(
            user=self.user, date='2024-01-15', vendor='Shopify',
            amount=Decimal('1500'), transaction_type='income',
        )
        response = self.client.get(reverse('finance'))
        self.assertEqual(response.status_code, 200)
        transactions = response.context['transactions']
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0].vendor, 'Shopify')

    def test_tax_calculator_get(self):
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'finance/tax_calculator.html')

    def test_tax_calculator_context_keys(self):
        response = self.client.get(reverse('tax_calculator'))
        self.assertIn('all_taxes', response.context)
        self.assertIn('period', response.context)
        self.assertIn('period_income', response.context)
        self.assertIn('capital_gain', response.context)

    def test_tax_calculator_unauthenticated(self):
        self.client.logout()
        response = self.client.get(reverse('tax_calculator'))
        self.assertRedirects(response, f'/accounts/login/?next={reverse("tax_calculator")}')

    def test_tax_calculator_set_business_type(self):
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type',
            'business_type': 'company_ltd',
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.business_type, 'company_ltd')

    def test_tax_calculator_set_capital_gain(self):
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'set_capital_gain',
            'capital_gain': '500000',
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        self.assertEqual(self.client.session['capital_gain'], '500000')

    def test_tax_calculator_clear_capital_gain(self):
        session = self.client.session
        session['capital_gain'] = '500000'
        session.save()
        response = self.client.get(reverse('tax_calculator'), {'clear_cg': '1'})
        self.assertRedirects(response, reverse('tax_calculator'))
        self.assertNotIn('capital_gain', self.client.session)

    def test_tax_calculator_set_period(self):
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'set_period',
            'period': 'yearly',
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        self.assertEqual(self.client.session['calc_period'], 'yearly')

    def test_tax_calculator_context_has_taxes(self):
        from datetime import date
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Client',
            amount=Decimal('500000'), transaction_type='income',
        )
        response = self.client.get(reverse('tax_calculator'))
        all_taxes = response.context['all_taxes']
        self.assertIn('total_all_taxes', all_taxes)
        self.assertIn('applicable_taxes', all_taxes)
        self.assertIn('business_type_key', all_taxes)
        self.assertIn('reference_links', all_taxes)
        self.assertGreater(all_taxes['total_all_taxes'], 0)

    def test_tax_calculator_estimates_when_no_income_in_period(self):
        from datetime import date, timedelta
        last_month = (date.today().replace(day=1) - timedelta(days=1)).replace(day=15)
        Transaction.objects.create(
            user=self.user, date=last_month, vendor='Old Client',
            amount=Decimal('1200000'), transaction_type='income',
        )
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['using_estimate'])
        self.assertGreater(response.context['period_income'], 0)
        all_taxes = response.context['all_taxes']
        self.assertGreater(all_taxes['total_all_taxes'], 0)

    def test_tax_calculator_no_estimate_when_income_in_period(self):
        from datetime import date
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Client',
            amount=Decimal('500000'), transaction_type='income',
        )
        response = self.client.get(reverse('tax_calculator'))
        self.assertFalse(response.context['using_estimate'])

    def test_tax_calculator_add_tax_record(self):
        from datetime import date
        from business.models import TaxRecord
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'add_tax', 'tax_type': 'vat', 'amount': '75000',
            'description': 'July VAT', 'date': date.today().isoformat(), 'paid': 'on',
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        rec = TaxRecord.objects.get(user=self.user, tax_type='vat', description='July VAT')
        self.assertTrue(rec.paid)
        self.assertEqual(rec.amount, Decimal('75000'))

    def test_tax_calculator_toggle_tax_record(self):
        from datetime import date
        from business.models import TaxRecord
        rec = TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'toggle_tax', 'tax_id': rec.id,
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        rec.refresh_from_db()
        self.assertTrue(rec.paid)

    def test_tax_calculator_delete_tax_record(self):
        from datetime import date
        from business.models import TaxRecord
        rec = TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        response = self.client.post(reverse('tax_calculator'), {
            'section': 'delete_tax', 'tax_id': rec.id,
        })
        self.assertRedirects(response, reverse('tax_calculator'))
        self.assertFalse(TaxRecord.objects.filter(id=rec.id).exists())

    def test_tax_calculator_context_has_tax_records(self):
        from datetime import date
        from business.models import TaxRecord
        TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('9000'),
            date=date.today(), paid=True,
        )
        TaxRecord.objects.create(
            user=self.user, tax_type='paye', amount=Decimal('4000'),
            date=date.today(), paid=False,
        )
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.context['tax_paid'], Decimal('9000'))
        self.assertEqual(response.context['tax_unpaid'], Decimal('4000'))
        self.assertEqual(len(response.context['tax_records']), 2)

    def test_tax_calculator_taxrecord_auto_created_with_income(self):
        from datetime import date
        from business.models import TaxRecord
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Client',
            amount=Decimal('500000'), transaction_type='income',
        )
        self.client.get(reverse('tax_calculator'))
        records = TaxRecord.objects.filter(user=self.user)
        self.assertGreater(len(records), 0, msg="No TaxRecords were auto-generated")
        for rec in records:
            self.assertFalse(rec.paid)
            self.assertIn(f'{rec.date.year}', str(rec.description))

    def test_tax_calculator_taxrecord_updates_when_amount_changes(self):
        from datetime import date
        from business.models import TaxRecord
        TaxRecord.objects.create(
            user=self.user, tax_type='vat',
            amount=Decimal('100'), description='Old computed VAT',
            date=date.today(), paid=False,
        )
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Big Client',
            amount=Decimal('10000000'), transaction_type='income',
        )
        self.client.get(reverse('tax_calculator'))
        vat_record = TaxRecord.objects.get(user=self.user, tax_type='vat',
                                           date__year=date.today().year)
        self.assertNotEqual(vat_record.amount, Decimal('100'),
                            msg="VAT amount should have been updated from computed tax")

    def test_tax_calculator_biz_not_chosen_by_default(self):
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['biz_chosen'])
        self.assertContains(response, 'Pick your setup first.')

    def test_tax_calculator_biz_chosen_after_setting_type(self):
        from datetime import date
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Client',
            amount=Decimal('500000'), transaction_type='income',
        )
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type', 'business_type': 'registered_business',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertTrue(response.context['biz_chosen'])
        self.assertContains(response, 'Make it Your Own')
        self.assertContains(response, 'Your Tax & Fees Picture')
        self.assertNotContains(response, 'Pick your setup first.')

    def test_tax_calculator_manual_income_override(self):
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_income', 'income': '850000',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.context['period_income'], Decimal('850000'))
        self.assertFalse(response.context['using_estimate'])
        self.assertEqual(response.context['manual_income'], Decimal('850000'))

    def test_tax_calculator_clear_manual_income(self):
        session = self.client.session
        session['manual_income'] = '850000'
        session.save()
        response = self.client.get(reverse('tax_calculator'), {'clear_income': '1'})
        self.assertRedirects(response, reverse('tax_calculator'))
        self.assertNotIn('manual_income', self.client.session)

    def test_tax_calculator_invalid_manual_income_rejected(self):
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_income', 'income': 'not-a-number',
        })
        self.assertNotIn('manual_income', self.client.session)

    def test_tax_calculator_income_source_transactions(self):
        from datetime import date
        Transaction.objects.create(
            user=self.user, date=date.today(), vendor='Client',
            amount=Decimal('500000'), transaction_type='income',
        )
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type', 'business_type': 'company_ltd',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.context['income_source'], 'transactions')
        self.assertEqual(len(response.context['income_txns']), 1)
        self.assertEqual(response.context['income_txns'][0].vendor, 'Client')
        self.assertContains(response, 'Where Your Numbers Come From')

    def test_tax_calculator_income_source_estimate(self):
        from datetime import date, timedelta
        last_month = (date.today().replace(day=1) - timedelta(days=1)).replace(day=15)
        Transaction.objects.create(
            user=self.user, date=last_month, vendor='Old Client',
            amount=Decimal('1200000'), transaction_type='income',
        )
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.context['income_source'], 'estimate')
        self.assertGreater(len(response.context['income_txns']), 0)

    def test_tax_calculator_income_source_manual(self):
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type', 'business_type': 'company_ltd',
        })
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_income', 'income': '850000',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.context['income_source'], 'manual')
        self.assertContains(response, 'your typed income')

    def test_tax_calculator_story_card_context(self):
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type', 'business_type': 'registered_business',
        })
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_income', 'income': '1000000',
        })
        response = self.client.get(reverse('tax_calculator'))
        ctx = response.context
        self.assertTrue(ctx['biz_chosen'])
        self.assertGreater(ctx['monthly_income'], 0)
        self.assertGreaterEqual(ctx['combined_burden_pct'], 0)
        self.assertLessEqual(ctx['combined_burden_pct'], 100)
        self.assertLessEqual(ctx['keep_pct'], 100)
        self.assertAlmostEqual(
            float(ctx['combined_burden_pct'] + ctx['keep_pct']), 100.0, delta=0.2,
        )
        self.assertContains(response, 'Your Money Story')
        self.assertContains(response, 'See Full Breakdown')
        self.assertContains(response, "That's what enters your pocket every month.")
        self.assertNotContains(response, 'Na wetin enter your pocket every month.')

    def test_tax_calculator_pidgin_language_renders_pidgin(self):
        self.user.profile.language = 'pidgin'
        self.user.profile.save(update_fields=['language'])
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_business_type', 'business_type': 'registered_business',
        })
        self.client.post(reverse('tax_calculator'), {
            'section': 'set_income', 'income': '1000000',
        })
        response = self.client.get(reverse('tax_calculator'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Make am Your Own')
        self.assertContains(response, 'Na wetin enter your pocket every month.')
        self.assertContains(response, 'Where Your Numbers Dey Come From')
        self.assertContains(response, 'Everything you go pay')
        self.assertNotContains(response, 'Make it Your Own')

    def test_tax_calculator_unpaid_reminder_notification_created(self):
        from datetime import date
        from business.models import TaxRecord
        from dashboard.models import Notification
        TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        self.client.get(reverse('tax_calculator'))
        notif = Notification.objects.filter(user=self.user, notification_type='tax').first()
        self.assertIsNotNone(notif, "No tax reminder notification was created")
        self.assertEqual(notif.action_url, '/finance/tax-calculator/')
        self.assertIn('unpaid', notif.title)

    def test_tax_notification_language(self):
        from datetime import date
        from business.models import TaxRecord
        from dashboard.models import Notification
        TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        self.client.get(reverse('tax_calculator'))
        notif = Notification.objects.filter(user=self.user, notification_type='tax').first()
        self.assertIn('penalties add up', notif.message)
        self.assertNotIn('penalty dey add up', notif.message)

        self.user.profile.language = 'pidgin'
        self.user.profile.save(update_fields=['language'])
        Notification.objects.filter(user=self.user).delete()
        self.client.get(reverse('tax_calculator'))
        notif = Notification.objects.filter(user=self.user, notification_type='tax').first()
        self.assertIn('penalty dey add up', notif.message)

    def test_tax_calculator_unpaid_reminder_dedup_same_day(self):
        from datetime import date
        from business.models import TaxRecord
        from dashboard.models import Notification
        TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        self.client.get(reverse('tax_calculator'))
        self.client.get(reverse('tax_calculator'))
        today = timezone.localdate()
        count = Notification.objects.filter(
            user=self.user, notification_type='tax', created_at__date=today
        ).count()
        self.assertEqual(count, 1, "Reminder notification should only fire once per day")

    def test_tax_calculator_no_reminder_when_all_paid(self):
        from datetime import date
        from business.models import TaxRecord
        from dashboard.models import Notification
        TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=True,
        )
        self.client.get(reverse('tax_calculator'))
        self.assertFalse(
            Notification.objects.filter(user=self.user, notification_type='tax').exists(),
            "No reminder should be created when all records are paid",
        )

    def test_tax_calculator_add_tax_creates_notification(self):
        from datetime import date
        from dashboard.models import Notification
        self.client.post(reverse('tax_calculator'), {
            'section': 'add_tax', 'tax_type': 'vat', 'amount': '75000',
            'description': 'July VAT', 'date': date.today().isoformat(),
        })
        notif = Notification.objects.filter(user=self.user, notification_type='tax').first()
        self.assertIsNotNone(notif)
        self.assertEqual(notif.title, 'Tax record added')

    def test_tax_calculator_toggle_tax_creates_notification(self):
        from datetime import date
        from business.models import TaxRecord
        from dashboard.models import Notification
        rec = TaxRecord.objects.create(
            user=self.user, tax_type='vat', amount=Decimal('5000'),
            date=date.today(), paid=False,
        )
        self.client.post(reverse('tax_calculator'), {
            'section': 'toggle_tax', 'tax_id': rec.id,
        })
        notif = Notification.objects.filter(user=self.user, notification_type='tax').first()
        self.assertIsNotNone(notif)
        self.assertIn('paid', notif.title)
