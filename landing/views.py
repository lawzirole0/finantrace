from django.shortcuts import render, redirect
from django.http import HttpResponse
from ideas.models import Idea

def health_check(request):
    return HttpResponse('ok')

def landing_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    idea_count = Idea.objects.filter(is_active=True).count()
    return render(request, 'landing/index.html', {
        'idea_count': idea_count,
    })

def pricing_view(request):
    plans_config = {
        'free': {
            'ideas_label': '9 ideas to browse',
            'detail_label': '1 full analysis',
        },
        'startup': {
            'ideas_label': 'Unlimited browsing',
            'detail_label': 'Full analysis on all',
        },
        'growing': {
            'ideas_label': 'Unlimited browsing',
            'detail_label': 'Full analysis on all',
        },
    }

    if request.user.is_authenticated:
        plan = request.user.profile.subscription_status or 'free'
    else:
        plan = 'free'

    context = {
        'all_ideas': Idea.objects.filter(is_active=True),
        'user_plan': plan,
        'plans_config': plans_config,
    }
    return render(request, 'payments/pricing.html', context)

def growth_guide_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing/growth_guide.html')
