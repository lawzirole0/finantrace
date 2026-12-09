from .models import PayoutAccount


class _LazyAccount:
    """Resolves the active payout account on first use — pages that never
    reference it (e.g. the dashboard) run zero extra queries."""

    def __init__(self):
        self._value = None
        self._loaded = False

    def _resolve(self):
        if not self._loaded:
            self._value = PayoutAccount.objects.filter(is_active=True).first()
            self._loaded = True
        return self._value

    def __bool__(self):
        return self._resolve() is not None

    def __getattr__(self, name):
        return getattr(self._resolve(), name)

    def __str__(self):
        account = self._resolve()
        return str(account) if account else ''


def payout_account(request):
    return {'PAYOUT_ACCOUNT': _LazyAccount()}