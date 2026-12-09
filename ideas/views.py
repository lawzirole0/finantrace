from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from decimal import Decimal, InvalidOperation
from .models import Idea, UserIdea, IdeaReminder, IdeaExpense
from .services.ai_generator import get_personalized_ideas
from .services.analyzer import analyze_idea
from .services.google_search import search_business_ideas
from .services.live_data import get_scaling_insights, get_live_stats


@login_required
def idea_feed_view(request):
    ideas = Idea.objects.filter(is_active=True)
    ai_ideas = None
    google_results = None
    search_query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', '').strip()
    industry = request.GET.get('industry', '').strip()
    risk = request.GET.get('risk', '').strip()
    max_cost = request.GET.get('max_cost', '').strip()

    if search_query:
        ideas = ideas.filter(title__icontains=search_query) | ideas.filter(description__icontains=search_query)
        ideas = ideas.distinct()

    if industry:
        industries = request.GET.getlist('industry')
        if industries:
            ideas = ideas.filter(industry__in=industries)

    if risk:
        risks = request.GET.getlist('risk')
        if risks:
            ideas = ideas.filter(risk_level__in=risks)

    if max_cost:
        try:
            ideas = ideas.filter(startup_cost_min__lte=int(max_cost))
        except (ValueError, TypeError):
            pass

    if sort == 'demand':
        ideas = ideas.order_by('-market_demand')
    elif sort == 'cost':
        ideas = ideas.order_by('startup_cost_min')
    elif sort == 'profit':
        ideas = ideas.order_by('time_to_profit')

    if request.method == 'POST':
        if 'get_ai_suggestions' in request.POST:
            if request.user.profile.subscription_status != 'growing':
                messages.warning(request, 'AI idea suggestions are available on the Growing plan.')
                return redirect('payments_pricing')
            profile = request.user.profile
            interests = request.POST.get('interests', '')
            interests_list = [i.strip() for i in interests.split(',') if i.strip()] if interests else None
            ai_ideas = get_personalized_ideas(profile.profession, interests_list)
            if ai_ideas:
                messages.success(request, 'AI generated 3 personalized ideas based on your profile!')

        elif 'search_google' in request.POST:
            query = request.POST.get('google_query', '').strip()
            profile = request.user.profile
            interests = [query] if query else None
            google_results = search_business_ideas(profile.profession, interests)
            if google_results:
                messages.success(request, f'Found {len(google_results)} business ideas from the web!')

    context = {
        "ideas": ideas,
        "ai_ideas": ai_ideas,
        "google_results": google_results,
        "search_query": search_query,
        "active_industry": request.GET.getlist('industry'),
        "active_risk": request.GET.getlist('risk'),
        "active_max_cost": max_cost,
        "all_industries": Idea.INDUSTRY_CHOICES,
    }
    return render(request, 'ideas/feed.html', context)


@login_required
def idea_detail_view(request, idea_id):
    idea = get_object_or_404(Idea, id=idea_id, is_active=True)

    stats_query = ""
    stats_results = None
    if request.method == 'POST':
        if 'save_idea' in request.POST:
            if not UserIdea.objects.filter(user=request.user, title=idea.title).exists():
                UserIdea.objects.create(
                    user=request.user,
                    title=idea.title,
                    description=idea.description[:500],
                )
                messages.success(request, f'"{idea.title}" saved to your favorites!')
            else:
                messages.info(request, f'"{idea.title}" is already in your favorites.')
            return redirect('idea_detail', idea_id=idea.id)
        elif 'fetch_stats' in request.POST:
            stats_query = request.POST.get('stats_query', '').strip()
    else:
        stats_query = request.GET.get('stats', '').strip()

    if stats_query:
        stats_results = get_live_stats(stats_query)

    steps = [s.strip() for s in idea.steps_to_start.split('\n') if s.strip()]
    metrics = [m.strip() for m in idea.key_metrics.split('\n') if m.strip()]

    profile = request.user.profile
    scaling_limit = 3 if profile.subscription_status == 'free' else 6
    scaling_insights = get_scaling_insights(idea.title, idea.industry)[:scaling_limit]

    match_score = 0
    if profile.profession == 'freelancer' and idea.startup_cost_min <= 10000:
        match_score = 85
    elif profile.profession in ('retail', 'food') and 'local' in idea.title.lower():
        match_score = 78
    elif profile.profession in ('service', 'creator') and idea.ease_of_entry == 'easy':
        match_score = 82
    else:
        match_score = 65

    similar = Idea.objects.filter(
        industry=idea.industry, is_active=True
    ).exclude(id=idea.id)[:3]

    circle_offset = 352 - (352 * match_score / 100)

    context = {
        "idea": idea,
        "steps": steps,
        "metrics": metrics,
        "match_score": match_score,
        "circle_offset": circle_offset,
        "similar": similar,
        "scaling_insights": scaling_insights,
        "stats_query": stats_query,
        "stats_results": stats_results,
    }
    return render(request, 'ideas/detail.html', context)


@login_required
def notepad_view(request):
    ideas = UserIdea.objects.filter(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action', 'create')

        if action == 'create':
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            if title:
                idea = UserIdea.objects.create(
                    user=request.user,
                    title=title,
                    description=description,
                )
                messages.success(request, f'"{title}" saved to your notepad!')
                return redirect('idea_notepad_detail', idea_id=idea.id)
            else:
                messages.error(request, 'Please enter an idea title.')

        elif action == 'delete':
            idea_id = request.POST.get('idea_id')
            idea = get_object_or_404(UserIdea, id=idea_id, user=request.user)
            idea.delete()
            messages.success(request, 'Idea deleted.')
            return redirect('idea_notepad')

    return render(request, 'ideas/notepad.html', {'ideas': ideas})


@login_required
def notepad_detail_view(request, idea_id):
    idea = get_object_or_404(UserIdea, id=idea_id, user=request.user)
    reminders = IdeaReminder.objects.filter(idea=idea)

    stats_query = request.GET.get('stats', '').strip()
    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'fetch_stats':
            stats_query = request.POST.get('stats_query', '').strip()
        elif action == 'update':
            idea.title = request.POST.get('title', idea.title).strip()
            idea.description = request.POST.get('description', '').strip()
            idea.save()
            messages.success(request, 'Idea updated!')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'analyze':
            result = analyze_idea(idea.title, idea.description)
            if result:
                idea.analysis = result
                idea.is_analyzed = True
                idea.save()
                messages.success(request, 'AI analysis complete!')
            else:
                messages.error(request, 'Analysis failed. Check your Gemini API key or try again.')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'add_reminder':
            try:
                frequency = request.POST.get('frequency', 'daily')
                time_str = request.POST.get('time', '09:00')
                day_of_week = int(request.POST.get('day_of_week', 0))
                hours, minutes = map(int, time_str.split(':'))
                if not (0 <= hours <= 23 and 0 <= minutes <= 59):
                    raise ValueError("Invalid time")
                if day_of_week not in range(7):
                    day_of_week = 0
                reminder_time = timezone.datetime(2000, 1, 1, hours, minutes).time()
                IdeaReminder.objects.create(
                    user=request.user,
                    idea=idea,
                    frequency=frequency,
                    time=reminder_time,
                    day_of_week=day_of_week if frequency == 'weekly' else 0,
                )
                messages.success(request, f'{frequency.title()} reminder set for {time_str}!')
            except (ValueError, TypeError):
                messages.error(request, 'Invalid time format. Use HH:MM (e.g. 09:00).')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'delete_reminder':
            reminder_id = request.POST.get('reminder_id')
            IdeaReminder.objects.filter(id=reminder_id, user=request.user).delete()
            messages.success(request, 'Reminder removed.')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'set_budget':
            try:
                budget = Decimal(request.POST.get('target_budget', '0').replace(',', ''))
                if budget < 0:
                    raise ValueError("Budget cannot be negative")
                idea.target_budget = budget
                saved = Decimal(request.POST.get('amount_saved', '0').replace(',', ''))
                if saved >= 0:
                    idea.amount_saved = saved
                launch_str = request.POST.get('launch_date', '')
                if launch_str:
                    idea.launch_date = launch_str
                idea.status = request.POST.get('status', idea.status)
                idea.save()
                messages.success(request, 'Budget updated!')
            except (InvalidOperation, ValueError):
                messages.error(request, 'Please enter valid numbers for budget.')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'add_expense':
            try:
                description = request.POST.get('expense_description', '').strip()
                amount = Decimal(request.POST.get('expense_amount', '0').replace(',', ''))
                category = request.POST.get('expense_category', 'other')
                date_str = request.POST.get('expense_date', '')
                notes = request.POST.get('expense_notes', '').strip()

                if not description:
                    raise ValueError("Description required")
                if amount <= 0:
                    raise ValueError("Amount must be positive")

                expense_date = timezone.now().date()
                if date_str:
                    from datetime import datetime
                    expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()

                IdeaExpense.objects.create(
                    idea=idea,
                    user=request.user,
                    description=description,
                    amount=amount,
                    category=category,
                    date=expense_date,
                    notes=notes,
                )
                idea.amount_saved = idea.total_invested
                idea.save()
                messages.success(request, f'Expense of ₦{amount:,.2f} added!')
            except (InvalidOperation, ValueError) as e:
                messages.error(request, str(e) if str(e) else 'Please fill in all required fields correctly.')
            return redirect('idea_notepad_detail', idea_id=idea.id)

        elif action == 'delete_expense':
            expense_id = request.POST.get('expense_id')
            IdeaExpense.objects.filter(id=expense_id, user=request.user, idea=idea).delete()
            idea.amount_saved = idea.total_invested
            idea.save()
            messages.success(request, 'Expense removed.')
            return redirect('idea_notepad_detail', idea_id=idea.id)

    expenses = idea.idea_expenses.all()[:20]
    scaling_limit = 3 if request.user.profile.subscription_status == 'free' else 6
    scaling_insights = get_scaling_insights(idea.title)[:scaling_limit]
    stats_results = get_live_stats(stats_query) if stats_query else None
    return render(request, 'ideas/notepad_detail.html', {
        'idea': idea,
        'reminders': reminders,
        'expenses': expenses,
        'scaling_insights': scaling_insights,
        'stats_query': stats_query,
        'stats_results': stats_results,
    })
