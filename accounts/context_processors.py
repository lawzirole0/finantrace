import logging
from .models import CURRENCY_SYMBOLS

logger = logging.getLogger(__name__)

def profile_context(request):
    """Makes user profile fields available directly in templates."""
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            currency_code = profile.currency or 'NGN'
            return {
                'user_profession': profile.profession,
                'trial_uses_remaining': profile.trial_uses_remaining,
                'trial_uses_percent': profile.trial_uses_percent,
                'currency_code': currency_code,
                'currency_symbol': CURRENCY_SYMBOLS.get(currency_code, '₦'),
                'lang': profile.language or 'english',
            }
        except Exception as e:
            logger.warning("Profile context error: %s", e)
    return {
        'currency_code': 'NGN',
        'currency_symbol': '₦',
        'lang': 'english',
    }
