import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from payments.models import UserPayoutAccount

from .services import get_wallet


@login_required
def wallet_view(request):
    wallet = get_wallet(request.user)
    transactions = wallet.transactions.all()[:30]
    payout = getattr(request.user, 'payout_account', None)

    if request.method == 'POST':
        return _save_payout_account(request, payout)

    return render(request, 'wallet/wallet.html', {
        'wallet': wallet,
        'transactions': transactions,
        'payout': payout,
    })


def _save_payout_account(request, payout):
    bank = (request.POST.get('bank_name') or '').strip()
    name = (request.POST.get('account_name') or '').strip()
    number = (request.POST.get('account_number') or '').strip()

    if not bank or not name or not re.fullmatch(r'\d{10,11}', number):
        messages.error(request, 'Enter the bank name, the account name, and a valid 10–11 digit account number.')
        return render(request, 'wallet/wallet.html', {
            'wallet': get_wallet(request.user),
            'transactions': get_wallet(request.user).transactions.all()[:30],
            'payout': getattr(request.user, 'payout_account', None),
        })

    if payout is None:
        payout = UserPayoutAccount(user=request.user)
    payout.bank_name = bank
    payout.account_name = name
    payout.account_number = number
    payout.save()

    messages.success(request, 'Your payout account was saved. It will be shown as the pay target on your completed jobs.')
    return _render_wallet(request)


def _render_wallet(request):
    wallet = get_wallet(request.user)
    return render(request, 'wallet/wallet.html', {
        'wallet': wallet,
        'transactions': wallet.transactions.all()[:30],
        'payout': getattr(request.user, 'payout_account', None),
    })