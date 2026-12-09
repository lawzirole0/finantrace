from django.urls import reverse

from .models import SkillListing


def get_onboarding(user):
    """Return a dict describing the user's first-run setup progress.

    The checklist adapts to the user's role:
      - everyone: verify email, complete profile
      - worker/both: list a skill, go online & available
    The panel disappears automatically once every applicable step is done.
    """
    prof = user.profile
    role = prof.role

    steps = []
    steps.append(_step('email', 'Verify your email', prof.email_verified, 'mark_email_unread',
                       reverse('resend_verification'), 'Verify now'))
    steps.append(_step('profile', 'Complete your profile (phone, area, bio)',
                       bool(prof.phone and prof.area and prof.bio),
                       'person', reverse('settings'), 'Complete now'))

    if role in ('worker', 'both'):
        has_skill = SkillListing.objects.filter(user=user, is_active=True).exists()
        steps.append(_step('skill', 'List your skill so people can find you', has_skill,
                           'handyman', f"{reverse('delivery_hub')}?tab=post", 'List now'))
        steps.append(_step('online', 'Go online & available for work', prof.available_now,
                           'online_prediction', f"{reverse('delivery_hub')}?tab=post", 'Go online'))

    done = sum(1 for s in steps if s['done'])
    total = len(steps)
    return {
        'steps': steps,
        'done': done,
        'total': total,
        'complete': done == total,
        'progress': round((done / total) * 100) if total else 100,
    }


def _step(key, label, done, icon, cta_url, cta_text):
    return {
        'key': key,
        'label': label,
        'done': done,
        'icon': icon,
        'cta_url': cta_url,
        'cta_text': cta_text,
    }