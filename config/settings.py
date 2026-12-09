import sys
from pathlib import Path
from decouple import config
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Onboarding & auth
    'landing',
    'accounts',
    # Core free features
    'dashboard',
    'reconciliation',
    'settings_app',
    # Idea discovery & planning
    'ideas',

    # Business management
    'business',
    'finance',
    # Communication
    'connections',
    'chat',
    'calls',
    # Payments
    'payments',
    'wallet',
    # Market
    'delivery',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'accounts.middleware.EnsureProfileMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.csrf',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'accounts.context_processors.profile_context',
                'dashboard.context_processors.notification_count',
                'chat.context_processors.chat_unread_count',
                'wallet.context_processors.wallet_context',
                'calls.context_processors.call_settings',
                'payments.context_processors.payout_account',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASE_URL = config('DATABASE_URL', default='')

if DATABASE_URL:
    DATABASES = {'default': dj_database_url.config(default=DATABASE_URL, conn_max_age=600)}
elif config('USE_SQLITE', default=True, cast=bool):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME', default='finantrace'),
            'USER': config('DB_USER', default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default=''),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
            'CONN_MAX_AGE': config('DB_CONN_MAX_AGE', default=600, cast=int),
        }
    }

AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailAuthBackend',
    'django.contrib.auth.backends.ModelBackend',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Speed up the test suite: PBKDF2 with 720k iterations costs ~2.2s per user in
# tests. Cheap hasher is fine for tests only; production still uses PBKDF2.
if 'test' in sys.argv:
    PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.MD5PasswordHasher',
        'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    ]

# Signup bot protection
SIGNUP_MIN_SECONDS = config('SIGNUP_MIN_SECONDS', default=3, cast=int)
SIGNUP_RATE_LIMIT = config('SIGNUP_RATE_LIMIT', default=5, cast=int)
SIGNUP_RATE_WINDOW = config('SIGNUP_RATE_WINDOW', default=3600, cast=int)

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

CALLS_ICE_SERVERS = [
    {'urls': ['stun:stun.l.google.com:19302', 'stun:stun1.l.google.com:19302']},
]

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/'

EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='finanTrace <noreply@finantrace.app>')

GEMINI_API_KEY = config('GEMINI_API_KEY', default='')

GOOGLE_CSE_API_KEY = config('GOOGLE_CSE_API_KEY', default='')
GOOGLE_CSE_CX = config('GOOGLE_CSE_CX', default='')

# Flutterwave payment gateway
FLW_PUBLIC_KEY = config('FLW_PUBLIC_KEY', default='')
FLW_SECRET_KEY = config('FLW_SECRET_KEY', default='')
FLW_ENCRYPTION_KEY = config('FLW_ENCRYPTION_KEY', default='')
FLW_WEBHOOK_HASH = config('FLW_WEBHOOK_HASH', default='')
FLW_DEFAULT_CURRENCY = config('FLW_DEFAULT_CURRENCY', default='NGN')
FLW_LIVE = config('FLW_LIVE', default=False, cast=bool)

# Always-on security settings (even in DEBUG)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = 3600
CSRF_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True

REDIS_URL = config('REDIS_URL', default=config('REDIS_TLS_URL', default=''))

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'finantrace-cache',
    }
}

SESSION_ENGINE = 'django.contrib.sessions.backends.db'

if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'KEY_PREFIX': 'finantrace',
            'TIMEOUT': 300,
            'OPTIONS': {
                'IGNORE_EXCEPTIONS': True,
            },
        }
    }
    # Redis-backed sessions with DB fallback (survives cache eviction/restarts)
    SESSION_ENGINE = 'django.contrib.sessions.backends.cached_db'

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='https://finantrace.onrender.com').split(',')
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True

# ── Celery (background tasks) ──────────────────────────────────────
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=REDIS_URL or 'redis://127.0.0.1:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=REDIS_URL or 'redis://127.0.0.1:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000

DJANGO_LOG_LEVEL = config('DJANGO_LOG_LEVEL', default='INFO')

# The file handler only works if its directory exists — on ephemeral hosts
# (Render, Docker) the repo's empty logs/ dir is not kept by git, so we create
# it here. If it can't be created we fall back to console-only logging instead
# of crashing at startup.
_log_dir = BASE_DIR / 'logs'
try:
    _log_dir.mkdir(parents=True, exist_ok=True)
except OSError:
    _log_dir = None

_log_handlers = ['console']
_log_file_handler = {}
if _log_dir is not None:
    _log_handlers.append('file')
    _log_file_handler['file'] = {
        'class': 'logging.FileHandler',
        'filename': _log_dir / 'finantrace.log',
        'formatter': 'verbose',
    }

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        **_log_file_handler,
    },
    'root': {
        'handlers': _log_handlers,
        'level': DJANGO_LOG_LEVEL,
    },
    'loggers': {
        'django': {
            'handlers': _log_handlers,
            'level': DJANGO_LOG_LEVEL,
            'propagate': False,
        },
        'django.request': {
            'handlers': _log_handlers,
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': _log_handlers,
            'level': 'WARNING',
            'propagate': False,
        },
    },
}
