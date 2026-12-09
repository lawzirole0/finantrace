from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import F, Count, Q
from accounts.models import UserProfile
from .models import DailyReport
from .services.trace_engine import TraceResult

@login_required
def new_report_view(request):
    profile = request.user.profile
    context = {
        "trial_uses_remaining": profile.trial_uses_remaining,
    }
    return render(request, 'reconciliation/new_report.html', context)

@login_required
def trace_result_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        try:
            opening = Decimal(str(request.POST.get('opening', 0)))
            deposits = Decimal(str(request.POST.get('deposits', 0)))
            withdrawals = Decimal(str(request.POST.get('withdrawals', 0)))
            closing = Decimal(str(request.POST.get('closing', 0)))
        except (InvalidOperation, TypeError):
            messages.error(request, 'Please enter valid numeric values.')
            return redirect('new_report')

        result = TraceResult(opening, deposits, withdrawals, closing)

        if profile.trial_uses_remaining > 0 or profile.subscription_status != 'free':
            report = DailyReport.objects.create(
                user=request.user,
                opening_balance=opening,
                total_deposits=deposits,
                total_withdrawals=withdrawals,
                closing_balance=closing,
            )
            if profile.subscription_status == 'free':
                UserProfile.objects.filter(pk=profile.pk, trial_uses_remaining__gt=0).update(
                    trial_uses_remaining=F('trial_uses_remaining') - 1
                )

            context = result.to_context()
            context['report'] = report
            context['recent_reports'] = list(DailyReport.objects.filter(
                user=request.user
            ).only('created_at', 'closing_balance', 'is_balanced').order_by('-created_at')[:5])
            return render(request, 'reconciliation/result.html', context)
        else:
            messages.error(request, 'No free uses remaining. Please upgrade to continue.')
            return redirect('payments_pricing')

    return redirect('new_report')


@login_required
def report_history_view(request):
    stats = DailyReport.objects.filter(user=request.user).aggregate(
        total=Count('id'),
        balanced=Count('id', filter=Q(is_balanced=True)),
    )
    total = stats['total']
    balanced = stats['balanced']
    accuracy = round(balanced / total * 100, 1) if total else 0
    reports = DailyReport.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'reconciliation/history.html', {
        'reports': reports,
        'total': total,
        'balanced_count': balanced,
        'accuracy': accuracy,
    })
