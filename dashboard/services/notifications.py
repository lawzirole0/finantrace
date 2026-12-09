from datetime import timedelta
from django.utils import timezone
from django.db.models import Count
from ..models import Notification
from business.models import Goal, TaxRecord, Task


def create_notification(user, ntype, title, message, icon='notifications', color='#0043ce', action_url=''):
    return Notification.objects.create(
        user=user, notification_type=ntype, title=title, message=message,
        icon=icon, color=color, action_url=action_url,
    )


def tr(lang, pidgin, english):
    return pidgin if lang == 'pidgin' else english


def generate_notifications(user, wake_streak=0, today_checkin=None, lang='english'):
    today = timezone.localdate()

    today_notif_types = set(
        Notification.objects.filter(
            user=user, created_at__date=today,
            notification_type__in=['tip', 'daily', 'streak', 'tax', 'goal']
        ).values_list('notification_type', flat=True)
    )

    if wake_streak in {3, 7, 14, 21, 30}:
        milestones = {3: '3 days', 7: '1 week', 14: '2 weeks', 21: '3 weeks', 30: '1 month'}
        label = milestones[wake_streak]
        if 'streak' not in today_notif_types:
            create_notification(
                user, 'streak',
                f'{wake_streak} day streak!',
                tr(lang, f'You don reach {label} of checking your money. Keep am up!',
                   f'You reached {label} of checking your money. Keep it up!'),
                icon='local_fire_department', color='#c2410c',
                action_url='/dashboard/',
            )

    if 'tip' not in today_notif_types:
        day_of_week = today.weekday()
        tips = {
            0: ('Start tracking your expenses today. Write down every kobo wey you spend. Na the first step to control your money.',
                'Start tracking your expenses today. Write down every kobo you spend. That is the first step to controlling your money.'),
            1: ('Set aside at least 10% of any money wey you receive today. Future you go thank you.',
                'Set aside at least 10% of any money you receive today. Your future self will thank you.'),
            2: ('Review your business numbers today. If you no dey measure am, you no dey manage am.',
                'Review your business numbers today. If you do not measure it, you cannot manage it.'),
            3: ('Who fit help your business grow? Reach one person today — customer, mentor, or partner.',
                'Who can help your business grow? Reach one person today — customer, mentor, or partner.'),
            4: ('Check your pending tasks. Finish the small ones first. Momentum dey carry you.',
                'Check your pending tasks. Finish the small ones first. Momentum carries you.'),
            5: ('Look at your business goals. One small action today fit move you closer.',
                'Look at your business goals. One small action today can move you closer.'),
            6: ('Rest well today. Reflect on your week. Plan for the week wey dey come.',
                'Rest well today. Reflect on your week. Plan for the week ahead.'),
        }
        tip = tips.get(day_of_week)
        message = tr(lang, tip[0], tip[1]) if tip else 'Check your finanTrace dashboard to see your numbers today.'
        create_notification(
            user, 'tip', 'Daily Business Tip', message,
            icon='lightbulb', color='#c2410c',
            action_url='/dashboard/',
        )

    upcoming_goals = Goal.objects.filter(
        user=user, achieved=False, target_date__gte=today,
        target_date__lte=today + timedelta(days=7)
    )
    for goal in upcoming_goals:
        if 'goal' in today_notif_types:
            continue
        days_left = (goal.target_date - today).days
        create_notification(
            user, 'goal',
            f'Goal deadline soon: {goal.title[:40]}',
            f'{days_left} day{"s" if days_left > 1 else ""} remaining to reach your goal.',
            icon='flag', color='#006e2f',
            action_url='/dashboard/',
        )

    unpaid_count = TaxRecord.objects.filter(user=user, paid=False).count()
    if unpaid_count > 2 and 'tax' not in today_notif_types:
        create_notification(
            user, 'tax',
            f'{unpaid_count} unpaid tax records',
            tr(lang, 'You get unpaid tax records. Try to clear them before penalties dey add up.',
               'You have unpaid tax records. Try to clear them before penalties add up.'),
            icon='account_balance', color='#ba1a1a',
            action_url='/dashboard/',
        )

    if not today_checkin and 'daily' not in today_notif_types:
        create_notification(
            user, 'daily',
            tr(lang, 'How your day be?', 'How was your day?'),
            tr(lang, 'Tap to log your daily check-in — how work dey go, wetin you achieve today.',
               'Tap to log your daily check-in — how work is going and what you achieved today.'),
            icon='emoji_emotions', color='#0043ce',
            action_url='/dashboard/?checkin=true',
        )
