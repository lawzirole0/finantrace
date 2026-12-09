import os
import multiprocessing

# --- Server socket ---
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# --- Worker processes ---
# Rule of thumb: 2 * CPU cores + 1 for I/O-bound apps
workers = int(os.environ.get('WEB_CONCURRENCY', multiprocessing.cpu_count() * 2 + 1))
threads = int(os.environ.get('GUNICORN_THREADS', 4))
worker_class = 'gthread'

# --- Timeouts ---
timeout = 120
graceful_timeout = 30
keepalive = 5

# --- Logging ---
accesslog = '-'
errorlog = '-'
loglevel = os.environ.get('GUNICORN_LOG_LEVEL', 'info')

# --- Security ---
limit_request_line = 8190
limit_request_fields = 100
limit_request_field_size = 8190

# --- Server mechanics ---
preload_app = True
max_requests = 2000
max_requests_jitter = 200
