from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def subscription_required(plan='startup'):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            user_plan = request.user.profile.subscription_status
            required_plans = {'startup': ['startup', 'growing'], 'growing': ['growing']}
            if user_plan not in required_plans.get(plan, required_plans['startup']):
                plan_names = {'startup': 'Startup (₦7,500/mo)', 'growing': 'Growing (₦15,000/mo)'}
                msg = f'This feature requires the {plan_names.get(plan, "Startup")} plan or higher.'
                messages.warning(request, msg)
                return redirect('payments_pricing')
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
