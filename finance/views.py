from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Sum, Q
from django.views.decorators.csrf import csrf_exempt

from delivery.throttle import throttle

logger = logging.getLogger(__name__)
from .models import Transaction
from .services.calculator import get_cash_flow_summary
from .services.tax_calculator import compute_all_taxes, BUSINESS_TYPES, PERIOD_MULTIPLIERS, normalize_to_monthly
from .services.tax_guide import TAX_TIPS
from business.models import TaxRecord
from dashboard.models import Notification
from dashboard.services.notifications import create_notification

@login_required
def finance_overview_view(request):
    if request.method == 'POST':
        if 'add_transaction' in request.POST:
            vendor = request.POST.get('vendor', '').strip()
            amount = request.POST.get('amount', '').strip()
            ttype = request.POST.get('type', 'income')
            tdate = request.POST.get('date', '').strip()
            notes = request.POST.get('notes', '').strip()

            if not vendor or not amount:
                messages.error(request, 'Vendor and amount are required.')
            else:
                try:
                    amt = Decimal(amount)
                    if tdate:
                        y, m, d = map(int, tdate.split('-'))
                        tdate_obj = date(y, m, d)
                    else:
                        tdate_obj = date.today()

                    Transaction.objects.create(
                        user=request.user,
                        vendor=vendor,
                        amount=amt,
                        transaction_type=ttype,
                        date=tdate_obj,
                        notes=notes,
                        status='pending',
                    )
                    messages.success(request, f'{vendor} ({amt}) logged as {ttype}.')
                except (ValueError, TypeError, InvalidOperation):
                    messages.error(request, 'Invalid amount or date.')

            return redirect('finance')

        elif 'delete_transaction' in request.POST:
            txn_id = request.POST.get('transaction_id')
            try:
                txn = Transaction.objects.get(id=txn_id, user=request.user)
                txn.delete()
                messages.success(request, f'Transaction "{txn.vendor}" deleted.')
            except Transaction.DoesNotExist:
                messages.error(request, 'Transaction not found.')
            return redirect('finance')

        elif 'edit_transaction' in request.POST:
            txn_id = request.POST.get('transaction_id')
            try:
                txn = Transaction.objects.get(id=txn_id, user=request.user)
                vendor = request.POST.get('vendor', '').strip()
                amount = request.POST.get('amount', '').strip()
                ttype = request.POST.get('type', txn.transaction_type)
                tdate = request.POST.get('date', '').strip()
                notes = request.POST.get('notes', '').strip()

                if not vendor or not amount:
                    messages.error(request, 'Vendor and amount are required.')
                else:
                    amt = Decimal(amount)
                    if tdate:
                        y, m, d = map(int, tdate.split('-'))
                        tdate_obj = date(y, m, d)
                    else:
                        tdate_obj = txn.date

                    txn.vendor = vendor
                    txn.amount = amt
                    txn.transaction_type = ttype
                    txn.date = tdate_obj
                    txn.notes = notes
                    txn.save()
                    messages.success(request, f'Transaction "{vendor}" updated.')
            except (Transaction.DoesNotExist, ValueError, TypeError, InvalidOperation):
                messages.error(request, 'Could not update transaction.')
            return redirect('finance')

    is_free = request.user.profile.subscription_status == 'free'
    txn_qs = Transaction.objects.filter(user=request.user).order_by('-date')
    transactions_paginator = Paginator(txn_qs, 15)
    transactions_page = transactions_paginator.get_page(request.GET.get('page'))
    transactions = transactions_page.object_list
    summary = get_cash_flow_summary(request.user)

    discrepancies = Transaction.objects.filter(
        user=request.user, status='discrepancy'
    ).order_by('-date')[:5]

    context = {
        "transactions": transactions,
        "page_obj": transactions_page,
        "total_transactions": transactions_paginator.count,
        "summary": summary,
        "is_free_preview": is_free,
        "discrepancies": discrepancies,
    }
    return render(request, 'finance/overview.html', context)


@login_required
def tax_calculator_view(request):
    if 'clear_cg' in request.GET:
        request.session.pop('capital_gain', None)
        return redirect('tax_calculator')
    if 'clear_income' in request.GET:
        request.session.pop('manual_income', None)
        return redirect('tax_calculator')

    profile = request.user.profile
    today_date = date.today()
    year_ago = today_date - timedelta(days=365)

    period = request.session.get('calc_period', 'monthly')
    if period not in ('weekly', 'monthly', 'yearly'):
        period = 'monthly'

    if period == 'weekly':
        period_start = today_date - timedelta(days=today_date.weekday())
    elif period == 'yearly':
        period_start = today_date.replace(month=1, day=1)
    else:
        period_start = today_date.replace(day=1)

    period_totals = Transaction.objects.filter(
        user=request.user, date__gte=period_start
    ).aggregate(
        income=Sum('amount', filter=Q(transaction_type='income'), default=Decimal('0')),
        expenses=Sum('amount', filter=Q(transaction_type='expense'), default=Decimal('0')),
    )
    period_income = period_totals['income']
    period_expenses = period_totals['expenses']

    using_estimate = False
    if period_income <= 0:
        year_totals = Transaction.objects.filter(
            user=request.user, date__gte=year_ago
        ).aggregate(
            income=Sum('amount', filter=Q(transaction_type='income'), default=Decimal('0')),
            expenses=Sum('amount', filter=Q(transaction_type='expense'), default=Decimal('0')),
        )
        year_income = year_totals['income']
        year_expenses = year_totals['expenses']
        if year_income > 0:
            avg_monthly_income = (year_income / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
            avg_monthly_expenses = (year_expenses / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
            if period == 'weekly':
                period_income = (avg_monthly_income / PERIOD_MULTIPLIERS['weekly']['to_monthly']).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
                period_expenses = (avg_monthly_expenses / PERIOD_MULTIPLIERS['weekly']['to_monthly']).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
            elif period == 'yearly':
                period_income = (avg_monthly_income * 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
                period_expenses = (avg_monthly_expenses * 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
            else:
                period_income = avg_monthly_income
                period_expenses = avg_monthly_expenses
            using_estimate = True

    manual_income = request.session.get('manual_income')
    if manual_income is not None:
        try:
            manual_income = Decimal(str(manual_income))
        except (ValueError, TypeError, InvalidOperation):
            manual_income = None
        if manual_income is not None and manual_income > 0:
            period_income = manual_income
            using_estimate = False

    if manual_income is not None and manual_income > 0:
        income_source = 'manual'
        income_txns = []
    elif using_estimate:
        income_source = 'estimate'
        income_txns = Transaction.objects.filter(
            user=request.user, date__gte=year_ago
        ).order_by('-date')[:6]
    else:
        income_source = 'transactions'
        income_txns = Transaction.objects.filter(
            user=request.user, date__gte=period_start
        ).order_by('-date')[:6]
    income_source_label = {
        'manual': 'your typed income',
        'estimate': 'an estimate from your last 12 months of logged income',
        'transactions': f'your logged transactions for this {period}',
    }[income_source]

    bt_key = profile.business_type or 'individual_freelancer'
    session_bt = request.session.get('business_type')
    if session_bt and session_bt in BUSINESS_TYPES:
        bt_key = session_bt
    if bt_key not in BUSINESS_TYPES:
        bt_key = 'individual_freelancer'
    biz_chosen = request.session.get('business_type_chosen', False)

    capital_gain = request.session.get('capital_gain', Decimal('0'))
    try:
        capital_gain = Decimal(str(capital_gain))
    except (ValueError, TypeError, InvalidOperation):
        capital_gain = Decimal('0')

    if request.method == 'POST':
        section = request.POST.get('section', '')
        if section == 'set_business_type':
            bt = request.POST.get('business_type', 'individual_freelancer')
            if bt in BUSINESS_TYPES:
                profile.business_type = bt
                profile.save(update_fields=['business_type'])
                request.session.pop('business_type', None)
                request.session['business_type_chosen'] = True
                messages.success(request, f'Business type set to {BUSINESS_TYPES[bt]["label"]}.')
            else:
                messages.error(request, 'Invalid business type selected.')
            return redirect('tax_calculator')
        if section == 'set_capital_gain':
            cg = request.POST.get('capital_gain', '0')
            try:
                Decimal(cg)
                request.session['capital_gain'] = cg
                messages.success(request, 'Capital gain amount saved.')
            except (ValueError, TypeError, InvalidOperation):
                messages.error(request, 'Invalid capital gain amount.')
            return redirect('tax_calculator')
        if section == 'set_period':
            p = request.POST.get('period', 'monthly')
            if p in ('weekly', 'monthly', 'yearly'):
                request.session['calc_period'] = p
                messages.success(request, f'Period changed to {p}.')
            return redirect('tax_calculator')
        if section == 'set_income':
            amt = request.POST.get('income', '').strip()
            try:
                val = Decimal(amt)
                if val > 0:
                    request.session['manual_income'] = str(val)
                    messages.success(request, 'Your income dey saved.' if profile.language == 'pidgin' else 'Your income saved.')
                else:
                    request.session.pop('manual_income', None)
                    messages.info(request, 'Using your logged transactions for income.')
            except (ValueError, TypeError, InvalidOperation):
                messages.error(request, 'Invalid income amount.')
            return redirect('tax_calculator')
        if section == 'add_tax':
            tax_type = request.POST.get('tax_type', 'vat')
            amount = request.POST.get('amount', '').strip()
            if amount:
                try:
                    record = TaxRecord.objects.create(
                        user=request.user, tax_type=tax_type, amount=Decimal(amount),
                        description=request.POST.get('description', ''),
                        date=request.POST.get('date') or today_date,
                        paid=request.POST.get('paid') == 'on',
                    )
                    create_notification(
                        request.user, 'tax',
                        'Tax record added',
                        f'{record.get_tax_type_display()} record of {record.amount:,.0f} don save to your Tax & Fees page.'
                        if profile.language == 'pidgin'
                        else f'{record.get_tax_type_display()} record of {record.amount:,.0f} saved to your Tax & Fees page.',
                        icon='receipt_long', color='#0043ce',
                        action_url='/finance/tax-calculator/',
                    )
                    messages.success(request, 'Tax record saved!')
                except (InvalidOperation, ValueError):
                    messages.error(request, 'Invalid amount.')
            else:
                messages.error(request, 'Amount is required.')
            return redirect('tax_calculator')
        if section == 'toggle_tax':
            tax = get_object_or_404(TaxRecord, id=request.POST.get('tax_id'), user=request.user)
            tax.paid = not tax.paid
            tax.save()
            create_notification(
                request.user, 'tax',
                f'Tax record marked {"paid" if tax.paid else "unpaid"}',
                f'{tax.get_tax_type_display()} of {tax.amount:,.0f} don mark as {"paid. Good job!" if tax.paid else "unpaid. Remember to pay am on time."}'
                if profile.language == 'pidgin'
                else f'{tax.get_tax_type_display()} of {tax.amount:,.0f} marked as {"paid. Good job!" if tax.paid else "unpaid. Remember to pay it on time."}',
                icon='check_circle' if tax.paid else 'radio_button_unchecked',
                color='#006e2f' if tax.paid else '#ba1a1a',
                action_url='/finance/tax-calculator/',
            )
            return redirect('tax_calculator')
        if section == 'delete_tax':
            TaxRecord.objects.filter(id=request.POST.get('tax_id'), user=request.user).delete()
            return redirect('tax_calculator')

    all_taxes = compute_all_taxes(period_income, period_expenses, capital_gain=capital_gain, business_type=bt_key, period=period, lang=profile.language)
    monthly_income = normalize_to_monthly(period_income, period).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    combined_burden_pct = all_taxes['total_tax_burden_pct'] + all_taxes['total_fee_burden_pct']
    keep_pct = (Decimal('100') - combined_burden_pct).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)

    tax_type_map = {
        'Personal Income Tax (PAYE/self-assessment)': 'paye',
        'VAT (7.5%)': 'vat',
        'Company Income Tax (CIT)': 'income_tax',
        'Withholding Tax (as agent)': 'withholding',
        'Development Levy (4% of assessable profit)': 'development_levy',
        'Business Premises Registration': 'business_premises',
    }
    year_start = date(today_date.year, 1, 1)
    year_end = date(today_date.year, 12, 31)
    for tax in all_taxes.get('applicable_taxes', []):
        tt = tax_type_map.get(tax['name'])
        if tt and tax['annual'] > 0:
            existing = TaxRecord.objects.filter(
                user=request.user, tax_type=tt,
                date__gte=year_start, date__lte=year_end,
            ).first()
            if existing:
                if existing.amount != tax['annual']:
                    existing.amount = tax['annual']
                    existing.description = f'Computed {tax["name"]} for {today_date.year}'
                    existing.save()
            else:
                TaxRecord.objects.create(
                    user=request.user, tax_type=tt,
                    amount=tax['annual'],
                    description=f'Computed {tax["name"]} for {today_date.year}',
                    date=today_date, paid=False,
                )

    unpaid_count = TaxRecord.objects.filter(user=request.user, paid=False).count()
    reminder_today = timezone.localdate()
    if unpaid_count > 0 and not Notification.objects.filter(
        user=request.user, notification_type='tax', created_at__date=reminder_today
    ).exists():
        create_notification(
            request.user, 'tax',
            f'{unpaid_count} unpaid tax record{"s" if unpaid_count != 1 else ""}',
            'You get unpaid tax records on your Tax & Fees page. Try to clear them before penalty dey add up.'
            if profile.language == 'pidgin'
            else 'You have unpaid tax records on your Tax & Fees page. Try to clear them before penalties add up.',
            icon='account_balance', color='#ba1a1a',
            action_url='/finance/tax-calculator/',
        )

    context = {
        'all_taxes': all_taxes,
        'period': period,
        'period_income': period_income,
        'period_expenses': period_expenses,
        'monthly_income': monthly_income,
        'combined_burden_pct': combined_burden_pct,
        'keep_pct': keep_pct,
        'capital_gain': capital_gain,
        'manual_income': manual_income if manual_income is not None else Decimal('0'),
        'biz_chosen': biz_chosen,
        'using_estimate': using_estimate,
        'income_source': income_source,
        'income_source_label': income_source_label,
        'income_txns': income_txns,
        'tax_records': TaxRecord.objects.filter(user=request.user).order_by('-date')[:20],
        'tax_paid': TaxRecord.objects.filter(user=request.user).aggregate(
            total=Sum('amount', filter=Q(paid=True), default=Decimal('0'))
        )['total'],
        'tax_unpaid': TaxRecord.objects.filter(user=request.user).aggregate(
            total=Sum('amount', filter=Q(paid=False), default=Decimal('0'))
        )['total'],
        'tax_tips': TAX_TIPS,
        'today_date': today_date,
    }
    return render(request, 'finance/tax_calculator.html', context)


@login_required
@csrf_exempt
def tax_api(request):
    if throttle(f'tax_api:{request.user.id}', limit=30, period=60):
        return JsonResponse({'error': 'Too many requests'}, status=429)
    if request.method == 'GET':
        try:
            income = Decimal(request.GET.get('income', '0'))
            expenses = Decimal(request.GET.get('expenses', '0'))
            capital_gain = Decimal(request.GET.get('capital_gain', '0'))
            business_type = request.GET.get('business_type', 'individual_freelancer')
            period = request.GET.get('period', 'monthly')

            if business_type not in BUSINESS_TYPES:
                business_type = 'individual_freelancer'
            if period not in PERIOD_MULTIPLIERS:
                period = 'monthly'

            result = compute_all_taxes(income, expenses, capital_gain, business_type, period)

            def serialize(d):
                if isinstance(d, dict):
                    return {k: serialize(v) for k, v in d.items()}
                elif isinstance(d, list):
                    return [serialize(v) for v in d]
                elif isinstance(d, Decimal):
                    return float(d)
                return d

            data = serialize(result)
            data['business_types'] = {k: v['label'] for k, v in BUSINESS_TYPES.items()}
            data['periods'] = {k: v['label'] for k, v in PERIOD_MULTIPLIERS.items()}
            return JsonResponse(data)

        except Exception:
            logger.exception("tax_api error")
            return JsonResponse({'error': 'Calculation error.'}, status=400)

    return JsonResponse({
        'usage': {
            'method': 'GET',
            'params': {
                'income': 'Monthly income amount (required)',
                'expenses': 'Monthly expenses amount (default: 0)',
                'capital_gain': 'Capital gain amount (default: 0)',
                'business_type': f'One of: {", ".join(BUSINESS_TYPES.keys())} (default: individual_freelancer)',
                'period': 'One of: weekly, monthly, yearly (default: monthly)',
            },
            'example': '/finance/api/tax/?income=500000&expenses=200000&business_type=individual_freelancer&period=monthly',
        }
    }, status=200)
