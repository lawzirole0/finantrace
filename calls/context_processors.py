from django.conf import settings


def call_settings(request):
    return {
        'calls_ice': getattr(
            settings, 'CALLS_ICE_SERVERS',
            [{'urls': ['stun:stun.l.google.com:19302', 'stun:stun1.l.google.com:19302']}],
        ),
    }