from datetime import timedelta, date
from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django.http import JsonResponse
from reconciliation.models import DailyReport
from finance.models import Transaction
from finance.services.parser import parse_transaction
from business.models import Task, BusinessNote, DailyWorkLog, Contact, BusinessStrategy, Goal
from accounts.models import UserProfile
from accounts.states import STATE_CODES
from delivery.models import HireRequest, SkillCall, SkillListing
from delivery.onboarding import get_onboarding
from .models import Notification, DailyCheckIn
from .services.notifications import generate_notifications, create_notification


def _parse_date(raw):
    """Parse a YYYY-MM-DD date from a form field, returning None when invalid or empty."""
    raw = (raw or '').strip()
    if not raw:
        return None
    try:
        return timezone.datetime.strptime(raw, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None

DAILY_FOCUS = {
    0: "Take stock of last week — what work you did, what you achieved, what to improve.",
    1: "New week! Plan your top 3 work tasks for today and stay on track.",
    2: "Check your numbers and log what work you did yesterday. Consistency beats everything.",
    3: "Midweek check-in. How are your tasks going? Log your small progress.",
    4: "Think about your goals — what one thing today moves you closer? Do that thing.",
    5: "Who will you talk to today? Customer, supplier, partner? One conversation can change everything.",
    6: "Rest day. But still log what you achieved this week. Tomorrow is a fresh chance.",
}

DAILY_FOCUS_PIDGIN = {
    0: "Take stock of last week — what work you did, what you achieved, what to improve.",
    1: "New week! Plan your top 3 work tasks for today and stay on track.",
    2: "Check your numbers and log what work you did yesterday. Consistency dey beat everything.",
    3: "Midweek check-in. How your tasks dey go? Log your progress small.",
    4: "Think about your goals — what one thing today move you closer? Do that thing.",
    5: "Who you go talk to today? Customer, supplier, partner? One conversation fit change everything.",
    6: "Rest day. But still log what you achieve this week. Tomorrow na new chance.",
}

DAILY_FOCUS_TITLE = {
    0: "Week Review",
    1: "Plan Today",
    2: "Numbers & Work",
    3: "Midweek Progress",
    4: "Goal Getter",
    5: "People Day",
    6: "Rest & Reflect",
}

WAKE_MESSAGES = {
    0: ['Start today. Your future self will thank you.', 'The people who have money check it every day.', 'Open your eyes to your money. That is the first step.'],
    3: ['3 days running! You are on a roll.', 'You keep waking up to your money. Keep it up!', 'Consistency beats everything. Stay sharp!'],
    7: ['7 days straight! You are becoming a money person.', 'Your money discipline is no small thing.', 'One week of checking your numbers. It shows!'],
    14: ['14 days! Two weeks of knowing your money.', 'You have passed where many people stop. You are strong.', 'Your money sense grows every day.'],
    21: ['21 days! You are building a habit.', 'Three weeks straight. This is a lifestyle now.', 'I am impressed — 21 days of financial discipline.'],
    30: ['30 days! You completed one month. Legend!', 'Month 1 done. You are different from others.', 'One month of financial awareness. Your life has changed.'],
}

WAKE_MESSAGES_PIDGIN = {
    0: ['Start today. Your future self go thank you.', 'The people wey get money — dem dey check am every day.', 'Open your eyes to your money. Na the first step.'],
    3: ['3 days running! You dey on a roll.', 'You don dey wake up to your money. Keep am up!', 'Consistency dey beat everything. Stay sharp!'],
    7: ['7 days straight! You don become money person.', 'Your money discipline no be small thing.', 'One week of checking your numbers. E dey show!'],
    14: ['14 days! Two weeks of knowing your money.', 'You don pass where many people stop. You strong.', 'Your money sense dey grow every day.'],
    21: ['21 days! You dey form habit.', 'Three weeks straight. This na lifestyle now.', 'I go fear you — 21 days of financial discipline.'],
    30: ['30 days! You don finish one month. Legend!', 'Month 1 done. You dey different from others.', 'One month of financial awareness. Your life don change.'],
}


@login_required
def dashboard_view(request):
    profile = request.user.profile
    plan = profile.subscription_status or 'free'
    today_date = date.today()
    now = timezone.now()

    report_qs = DailyReport.objects.filter(user=request.user).order_by('-created_at')
    report_stats = report_qs.aggregate(
        total=Count('id'),
        balanced=Count('id', filter=Q(is_balanced=True)),
    )
    total_reports = report_stats['total']
    balanced_count = report_stats['balanced']
    recent_reports = report_qs[:5]
    recent_transactions = Transaction.objects.filter(
        user=request.user
    ).select_related('user').order_by('-date')[:5]

    if request.method == 'POST':
        if request.POST.get('quick_log'):
            raw = request.POST.get('raw_input', '').strip()
            if raw:
                parsed = parse_transaction(raw)
                vendor = parsed.get('vendor', 'Unknown')
                amount = parsed.get('amount', Decimal('0'))
                ttype = parsed.get('transaction_type', 'expense')
                notes = parsed.get('notes', '')
                if amount > 0:
                    Transaction.objects.create(
                        user=request.user, vendor=vendor, amount=amount,
                        transaction_type=ttype, date=today_date, status='pending', notes=notes,
                    )
                    messages.success(request, f'Logged ₦{amount:g} {ttype} — {vendor}')
                else:
                    messages.error(request, 'No amount found. Try: "spent 500 on transport"')
            return redirect('dashboard')

        section = request.POST.get('section', '')
        if section == 'add_task':
            title = request.POST.get('title', '').strip()
            if title:
                Task.objects.create(user=request.user, title=title, description=request.POST.get('description', ''),
                                    priority=request.POST.get('priority', 'medium'), due_date=_parse_date(request.POST.get('due_date')))
                messages.success(request, 'Task added!')
            return redirect('dashboard')
        if section == 'toggle_task':
            task = get_object_or_404(Task, id=request.POST.get('task_id'), user=request.user)
            task.completed = not task.completed
            task.status = 'done' if task.completed else 'pending'
            task.save()
            return redirect('dashboard')
        if section == 'edit_task':
            task = get_object_or_404(Task, id=request.POST.get('task_id'), user=request.user)
            title = request.POST.get('title', '').strip()
            if not title:
                messages.error(request, 'Task title cannot be empty.')
            else:
                task.title = title
                task.priority = request.POST.get('priority', task.priority)
                task.due_date = _parse_date(request.POST.get('due_date'))
                task.save()
                messages.success(request, 'Task updated.')
            return redirect('dashboard')
        if section == 'delete_task':
            Task.objects.filter(id=request.POST.get('task_id'), user=request.user).delete()
            return redirect('dashboard')
        if section == 'add_note':
            title = request.POST.get('title', '').strip()
            if title:
                BusinessNote.objects.create(user=request.user, title=title, content=request.POST.get('content', ''))
                messages.success(request, 'Note saved!')
            return redirect('dashboard')
        if section == 'delete_note':
            BusinessNote.objects.filter(id=request.POST.get('note_id'), user=request.user).delete()
            return redirect('dashboard')
        if section == 'log_work':
            desc = request.POST.get('description', '').strip()
            work_date = today_date
            work_date_raw = request.POST.get('date', '').strip()
            if work_date_raw:
                try:
                    parsed = timezone.datetime.strptime(work_date_raw, '%Y-%m-%d').date()
                except ValueError:
                    parsed = None
                if parsed is None:
                    messages.error(request, 'Enter a valid date (YYYY-MM-DD).')
                    return redirect('dashboard')
                if parsed > today_date:
                    messages.error(request, 'You cannot log work for a future date.')
                    return redirect('dashboard')
                work_date = parsed
            if desc:
                DailyWorkLog.objects.create(user=request.user, description=desc, category=request.POST.get('category', 'other'), date=work_date)
                if work_date == today_date:
                    messages.success(request, 'Work logged!')
                else:
                    messages.success(request, f'Work logged for {work_date.strftime("%b %d")}!')
            return redirect('dashboard')
        if section == 'edit_work':
            work_log = get_object_or_404(DailyWorkLog, id=request.POST.get('log_id'), user=request.user)
            desc = request.POST.get('description', '').strip()
            if not desc:
                messages.error(request, 'Work description cannot be empty.')
            else:
                work_log.description = desc
                work_log.category = request.POST.get('category', work_log.category)
                work_log.save()
                date_raw = request.POST.get('date', '').strip()
                if date_raw:
                    try:
                        parsed = timezone.datetime.strptime(date_raw, '%Y-%m-%d').date()
                    except ValueError:
                        parsed = None
                    if parsed is None:
                        messages.error(request, 'Enter a valid date (YYYY-MM-DD).')
                    elif parsed > today_date:
                        messages.error(request, 'You cannot move work to a future date.')
                    else:
                        work_log.date = parsed
                        work_log.save(update_fields=['date'])
                        messages.success(request, 'Work log updated.')
                else:
                    messages.success(request, 'Work log updated.')
            return redirect('dashboard')
        if section == 'delete_work':
            DailyWorkLog.objects.filter(id=request.POST.get('log_id'), user=request.user).delete()
            return redirect('dashboard')
        if section == 'save_strategy':
            strategy, _ = BusinessStrategy.objects.get_or_create(user=request.user)
            strategy.vision = request.POST.get('vision', '').strip()
            strategy.mission = request.POST.get('mission', '').strip()
            strategy.core_values = request.POST.get('core_values', '').strip()
            strategy.key_strategies = request.POST.get('key_strategies', '').strip()
            target_rev = request.POST.get('target_revenue', '').strip()
            try:
                strategy.target_revenue = Decimal(target_rev) if target_rev else None
            except (InvalidOperation, ValueError):
                messages.error(request, 'Target revenue must be a number (e.g. 500000).')
                return redirect('dashboard')
            target_d = request.POST.get('target_date', '').strip()
            strategy.target_date = _parse_date(target_d)
            strategy.save()
            messages.success(request, 'Business strategy saved!')
            return redirect('dashboard')
        if section == 'add_goal':
            title = request.POST.get('title', '').strip()
            if title:
                Goal.objects.create(user=request.user, title=title, description=request.POST.get('description', ''),
                                    category=request.POST.get('category', 'business'), target_date=_parse_date(request.POST.get('target_date')))
                messages.success(request, 'Goal added!')
            return redirect('dashboard')
        if section == 'toggle_goal':
            goal = get_object_or_404(Goal, id=request.POST.get('goal_id'), user=request.user)
            goal.achieved = not goal.achieved
            goal.save()
            return redirect('dashboard')
        if section == 'delete_goal':
            Goal.objects.filter(id=request.POST.get('goal_id'), user=request.user).delete()
            return redirect('dashboard')

    wake_streak = 0
    check_date = timezone.localdate()
    all_dates = list(report_qs.values_list('created_at__date', flat=True).distinct()[:30])
    for d in all_dates:
        if d == check_date:
            wake_streak += 1
            check_date -= timedelta(days=1)
        else:
            break

    milestone = None
    for m in [3, 7, 14, 21, 30]:
        if wake_streak < m:
            milestone = m
            break
    days_to_milestone = milestone - wake_streak if milestone else None
    hit = wake_streak in [3, 7, 14, 21, 30]
    msg_key = 30 if wake_streak >= 30 else 21 if wake_streak >= 21 else 14 if wake_streak >= 14 else 7 if wake_streak >= 7 else 3 if wake_streak >= 3 else 0
    is_pidgin = profile.language == 'pidgin'
    wake_dict = WAKE_MESSAGES_PIDGIN if is_pidgin else WAKE_MESSAGES
    msg_list = wake_dict[msg_key]
    quote = msg_list[wake_streak % len(msg_list)]

    day_of_week = now.weekday()

    today_checkin = DailyCheckIn.objects.filter(user=request.user, date=today_date).first()
    generate_notifications(request.user, wake_streak, today_checkin=today_checkin, lang=profile.language)
    user_notifications = Notification.objects.filter(user=request.user)[:20]

    if request.method == 'POST' and request.POST.get('section') == 'daily_checkin':
        mood = request.POST.get('mood', '')
        note = request.POST.get('note', '').strip()
        win = request.POST.get('win', '').strip()
        DailyCheckIn.objects.update_or_create(
            user=request.user, date=today_date,
            defaults={'mood': mood, 'note': note, 'win': win},
        )
        create_notification(
            request.user, 'daily', 'Check-in recorded!',
            'Your daily check-in don save. Keep tracking your journey!' if is_pidgin
            else 'Your daily check-in has been saved. Keep tracking your journey!',
            icon='emoji_emotions', color='#006e2f',
        )
        return redirect('dashboard')

    work_logs = DailyWorkLog.objects.filter(
        user=request.user, date__gte=today_date - timedelta(days=6)
    ).order_by('-date', '-created_at')[:50]
    work_by_date = {}
    for w in work_logs:
        work_by_date.setdefault(w.date, []).append(w)
    work_days = []
    for offset in range(6, -1, -1):
        day = today_date - timedelta(days=offset)
        entries = work_by_date.get(day, [])
        if entries or day == today_date:
            work_days.append({'date': day, 'entries': entries})

    context = {
        'onboarding': get_onboarding(request.user),
        'notifications': user_notifications,
        'today_checkin': today_checkin,
        'reports': recent_reports,
        'transactions': recent_transactions,
        'total_reports': total_reports,
        'balanced_count': balanced_count,
        'daily_focus_text': (DAILY_FOCUS_PIDGIN if is_pidgin else DAILY_FOCUS).get(day_of_week, DAILY_FOCUS[0]),
        'daily_focus_title': DAILY_FOCUS_TITLE.get(day_of_week, DAILY_FOCUS_TITLE[0]),
        'wake_streak': wake_streak,
        'motivation_quote': quote,
        'next_milestone': milestone,
        'days_to_milestone': days_to_milestone,
        'streak_milestone_hit': hit,
        'greeting': 'Good morning' if now.hour < 12 else 'Good afternoon' if now.hour < 17 else 'Good evening',
        'today': now,
        'today_date': today_date,
        'tasks': Task.objects.filter(user=request.user).order_by('-created_at')[:20],
        'notes': BusinessNote.objects.filter(user=request.user)[:10],
        'work_logs': work_logs,
        'work_days': work_days,
        'contacts': Contact.objects.filter(user=request.user)[:10],
        'strategy': BusinessStrategy.objects.filter(user=request.user).first(),
        'goals': Goal.objects.filter(user=request.user)[:10],
        'today_totals': Transaction.objects.filter(user=request.user, date=today_date).aggregate(
            expense_count=Count('id', filter=Q(transaction_type='expense')),
            expense_amount=Sum('amount', filter=Q(transaction_type='expense'), default=Decimal('0')),
            income_count=Count('id', filter=Q(transaction_type='income')),
            income_amount=Sum('amount', filter=Q(transaction_type='income'), default=Decimal('0')),
        ),
        'current_plan': {'name': plan.capitalize()},
        'is_paid': plan != 'free',
        'market_stats': {
            'skills_live': SkillListing.objects.filter(user=request.user, is_active=True).count(),
            'open_calls': SkillCall.objects.filter(status='open').count(),
            'placed': 0,
            'received': 0,
        },
    }
    recent_orders = list(
        HireRequest.objects.filter(
            Q(client=request.user) | Q(skill__user=request.user)
        ).select_related('skill', 'skill__user', 'client').order_by('-created_at')[:10]
    )
    context['placed_orders'] = [o for o in recent_orders if o.client_id == request.user.id][:5]
    context['received_orders'] = [o for o in recent_orders if o.skill.user_id == request.user.id][:5]
    context['market_stats']['placed'] = len(context['placed_orders'])
    context['market_stats']['received'] = len(context['received_orders'])
    context['open_calls'] = SkillCall.objects.filter(status='open').select_related('client').order_by('-created_at')[:3]

    my_state = profile.state if profile.state in STATE_CODES else ''
    nearby_profiles = []
    if my_state:
        nearby_profiles = list(
            UserProfile.objects.filter(state=my_state).exclude(user=request.user).select_related('user')[:60]
        )
    skill_map = {}
    for sl in SkillListing.objects.filter(is_active=True).order_by('-created_at'):
        skill_map.setdefault(sl.user_id, []).append(sl)
    nearby_people = []
    for p in nearby_profiles:
        skills = skill_map.get(p.user_id, [])
        if skills:
            nearby_people.append({'profile': p, 'skills': skills[:3], 'total': len(skills)})
    nearby_people.sort(key=lambda r: -r['total'])
    context['nearby_people'] = nearby_people[:3]
    context['nearby_count'] = len(nearby_profiles)
    context['nearby_state'] = my_state
    return render(request, 'dashboard/index.html', context)


@login_required
def notifications_view(request):
    qs = Notification.objects.filter(user=request.user)[:50]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return render(request, 'dashboard/notifications.html', {
        'notifications': qs,
        'unread_count': unread_count,
    })


@login_required
def mark_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.mark_read()
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'ok': True})
    referer = request.META.get('HTTP_REFERER', '')
    if referer and referer.startswith('/') and not referer.startswith('//'):
        return redirect(referer)
    return redirect('notifications')


@login_required
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'ok': True})
    return redirect('notifications')


@login_required
def daily_checkin_view(request):
    today = timezone.localdate()
    if request.method == 'POST':
        mood = request.POST.get('mood', '')
        note = request.POST.get('note', '').strip()
        win = request.POST.get('win', '').strip()
        DailyCheckIn.objects.update_or_create(
            user=request.user, date=today,
            defaults={'mood': mood, 'note': note, 'win': win},
        )
        create_notification(
            request.user, 'daily', 'Check-in recorded!',
            'Your daily check-in don save. Keep tracking your journey!'
            if request.user.profile.language == 'pidgin'
            else 'Your daily check-in has been saved. Keep tracking your journey!',
            icon='emoji_emotions', color='#006e2f',
        )
        messages.success(request, 'Check-in saved!')
        return redirect('dashboard')
    return redirect('dashboard')
