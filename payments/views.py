import hmac

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from delivery.models import HireRequest
from delivery.throttle import throttle

from .models import FlutterwavePayment, Subscription
from .services.flutterwave import (
    FlutterwaveError,
    initialize_checkout,
    process_charge_completed,
    verify_transaction,
)


@login_required
def manage_subscription_view(request):
    sub, _ = Subscription.objects.get_or_create(user=request.user)
    profile = request.user.profile
    plan_info = {
        'free': {'name': 'Free', 'price': '₦0', 'features': ['3 bank report checks', 'Basic features']},
        'startup': {'name': 'Startup', 'price': '₦7,500/mo', 'features': ['Unlimited bank checks', 'Full trace engine', 'Revenue tracking']},
        'growing': {'name': 'Growing', 'price': '₦15,000/mo', 'features': ['Everything in Startup', 'AI suggestions', 'Real-time alerts', 'Priority support']},
    }
    current = profile.subscription_status or 'free'
    return render(request, 'payments/manage.html', {
        'subscription': sub,
        'current_plan': current,
        'current_plan_info': plan_info.get(current, plan_info['free']),
    })


@login_required
def cancel_subscription_view(request):
    if request.method != 'POST':
        return redirect('manage_subscription')

    sub = Subscription.objects.filter(user=request.user).first()
    if not sub or not sub.is_active:
        messages.error(request, 'You don\'t have an active subscription to cancel.')
        return redirect('manage_subscription')

    sub.is_active = False
    sub.plan = 'free'
    sub.renews_at = None
    sub.save()

    profile = request.user.profile
    profile.subscription_status = 'free'
    profile.save(update_fields=['subscription_status'])

    messages.success(request, 'Your subscription has been cancelled. You are now on the Free plan.')
    return redirect('manage_subscription')


@login_required
def flutterwave_pay(request, hire_id):
    """Start a Flutterwave checkout for an unpaid skill order."""
    hire = get_object_or_404(HireRequest, id=hire_id, client=request.user)
    order_url = f'/delivery/orders/{hire.id}/'
    if hire.payment_method != 'flutterwave' or hire.payment_status not in ('none', 'failed'):
        messages.error(request, 'This order cannot be paid with Flutterwave.')
        return redirect(order_url)
    if not hire.escrow_amount or hire.escrow_amount <= 0:
        messages.error(request, 'This order has no outstanding amount to pay.')
        return redirect(order_url)
    redirect_url = request.build_absolute_uri('/payments/flutterwave/callback/')
    try:
        payment, link = initialize_checkout(request.user, hire, redirect_url)
    except FlutterwaveError as exc:
        messages.error(request, str(exc))
        return redirect(order_url)
    if link is None:
        messages.info(request, 'This order is already paid.')
        return redirect(order_url)
    return redirect(link)


@login_required
def flutterwave_callback(request):
    """Landing page Flutterwave redirects to after checkout — verify + hold."""
    tx_ref = request.GET.get('tx_ref', '')
    status = request.GET.get('status', '')
    txn_id = request.GET.get('transaction_id', '')
    payment = FlutterwavePayment.objects.filter(tx_ref=tx_ref).select_related('hire').first()
    if not payment:
        messages.error(request, 'We could not match that payment to an order.')
        return redirect('my_orders')
    order_url = f'/delivery/orders/{payment.hire_id}/' if payment.hire else '/wallet/'
    if payment.status == 'success':
        messages.info(request, 'That payment was already confirmed.')
        return redirect(order_url)
    if status.lower() != 'successful' or not txn_id:
        payment.status = 'failed'
        payment.error_message = f'Checkout returned status "{status}".'
        payment.save(update_fields=['status', 'error_message', 'updated_at'])
        messages.error(request, 'The payment did not complete. You can try again.')
        return redirect(order_url)
    try:
        data = verify_transaction(txn_id)
    except FlutterwaveError as exc:
        messages.error(request, f'We could not confirm your payment yet: {exc}')
        return redirect(order_url)
    process_charge_completed(payment, data)
    if payment.status == 'success':
        messages.success(request, 'Payment confirmed — your order is now in escrow.')
    else:
        messages.error(request, f'Payment failed: {payment.error_message}')
    return redirect(order_url)


@require_POST
@csrf_exempt
def flutterwave_webhook(request):
    """Flutterwave webhook — final backstop for charge.confirmed events."""
    ip = request.META.get('HTTP_X_FORWARDED_FOR', '') or request.META.get('REMOTE_ADDR', '')
    if throttle(f'flw_webhook:{ip}', limit=60, period=60):
        return JsonResponse({'status': 'rate-limited'}, status=429)
    if settings.FLW_WEBHOOK_HASH:
        provided = request.headers.get('verif-hash', '')
        if not hmac.compare_digest(provided, settings.FLW_WEBHOOK_HASH):
            return JsonResponse({'status': 'invalid-hash'}, status=403)
    elif not settings.DEBUG:
        return JsonResponse({'status': 'not-configured'}, status=403)

    try:
        payload = request.json() if hasattr(request, 'json') else __import__('json').loads(request.body or b'{}')
    except Exception:
        return JsonResponse({'status': 'bad-json'}, status=400)

    event = payload.get('event', '')
    data = payload.get('data') or {}
    if event == 'charge.completed':
        tx_ref = data.get('tx_ref', '')
        payment = FlutterwavePayment.objects.filter(tx_ref=tx_ref).select_related('hire').first()
        if payment and payment.status != 'success':
            txn_id = data.get('id')
            if not txn_id:
                return JsonResponse({'status': 'missing-id'}, status=400)
            # Never trust the payload's amount/status: re-verify server-side.
            try:
                verified = verify_transaction(txn_id)
            except FlutterwaveError:
                return JsonResponse({'status': 'verify-failed'}, status=502)
            process_charge_completed(payment, verified)
    elif event in ('transfer.completed', 'transfer.failed'):
        ref = data.get('reference', '')
        payment = FlutterwavePayment.objects.filter(transfer_ref=ref).first()
        if payment:
            payment.transfer_status = 'completed' if event == 'transfer.completed' else 'failed'
            payment.save(update_fields=['transfer_status', 'updated_at'])
    return JsonResponse({'status': 'ok'})