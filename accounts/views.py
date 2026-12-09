import logging
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.models import User

logger = logging.getLogger(__name__)
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.conf import settings
from django import forms
from django.contrib import messages
from django.core.cache import cache
from .forms import SignUpForm
from .states import NIGERIAN_STATES, STATE_AREAS

LOGIN_ATTEMPT_LIMIT = 5
LOGIN_ATTEMPT_TIMEOUT = 900

class EmailLoginForm(forms.Form):
    email = forms.EmailField(label='Email')
    password = forms.CharField(label='Password', widget=forms.PasswordInput)

    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')
        if email and password:
            self.user = authenticate(request=None, username=email, password=password)
            if self.user is None:
                raise forms.ValidationError('Invalid email or password.')
        return self.cleaned_data

    def get_user(self):
        return getattr(self, 'user', None)

def _get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR', '')

def login_view(request):
    if request.method == 'POST':
        ip = _get_client_ip(request)
        cache_key = f'login_attempts_{ip}'
        attempts = cache.get(cache_key, 0)

        if attempts >= LOGIN_ATTEMPT_LIMIT:
            messages.error(request, 'Too many login attempts. Please try again in 15 minutes.')
            return render(request, 'accounts/login.html', {'form': EmailLoginForm()})

        form = EmailLoginForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            if user is None:
                cache.set(cache_key, attempts + 1, LOGIN_ATTEMPT_TIMEOUT)
                messages.error(request, 'Invalid email or password.')
            else:
                cache.delete(cache_key)
                login(request, user)
                next_url = request.GET.get('next') or 'dashboard'
                if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    next_url = 'dashboard'
                return redirect(next_url)
        else:
            cache.set(cache_key, attempts + 1, LOGIN_ATTEMPT_TIMEOUT)
            messages.error(request, 'Invalid email or password.')
    else:
        form = EmailLoginForm()
    return render(request, 'accounts/login.html', {'form': form})

def signup_view(request):
    if request.method == 'POST':
        ip = _get_client_ip(request)
        cache_key = f'signup_attempts_{ip}'
        attempts = cache.get(cache_key, 0)

        if attempts >= settings.SIGNUP_RATE_LIMIT:
            messages.error(request, 'Too many signups from this network. Please try again later.')
            form = SignUpForm()
            request.session['signup_started'] = timezone.now().timestamp()
        else:
            started = request.session.get('signup_started') or 0
            elapsed = timezone.now().timestamp() - float(started)
            too_fast = elapsed < settings.SIGNUP_MIN_SECONDS

            form = SignUpForm(request.POST)
            if form.is_valid() and not too_fast:
                cache.delete(cache_key)
                user = form.save()
                login(request, user, backend='accounts.backends.EmailAuthBackend')
                send_verification_email(user, request)
                messages.success(request, 'Account created! Check your email to verify it — it keeps your account safe.')
                return redirect('dashboard')
            cache.set(cache_key, attempts + 1, settings.SIGNUP_RATE_WINDOW)
            if too_fast and form.is_valid():
                messages.error(request, 'Please take a moment to fill in your details.')
            else:
                messages.error(request, 'Please fix the errors below.')
    else:
        form = SignUpForm()

    request.session['signup_started'] = timezone.now().timestamp()
    return render(request, 'accounts/signup.html', {
        'form': form,
        'state_choices': NIGERIAN_STATES,
        'state_areas': STATE_AREAS,
    })


def send_verification_email(user, request):
    """Send a signed email-verification link to the user. Returns True if sent."""
    token = default_token_generator.make_token(user)
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    link = request.build_absolute_uri(reverse('verify_email', kwargs={'uidb64': uidb64, 'token': token}))
    subject = 'Verify your finanTrace email'
    body = (
        f"Hi {user.first_name or user.email},\n\n"
        f"Welcome to finanTrace. Please confirm your email address by clicking the link below:\n\n"
        f"{link}\n\n"
        f"This link expires soon. If you did not create an account, you can ignore this email.\n\n"
        f"— the finanTrace team"
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        return True
    except Exception:
        logger.exception("Failed to send verification email to %s", user.email)
        return False


def verify_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    if user is not None and user.is_active and default_token_generator.check_token(user, token):
        profile = getattr(user, 'profile', None)
        if profile is not None and not profile.email_verified:
            profile.email_verified = True
            profile.save(update_fields=['email_verified'])
        return render(request, 'accounts/verify_email_done.html', {
            'email': user.email,
            'is_authenticated': request.user.is_authenticated,
        })
    return render(request, 'accounts/verify_email_invalid.html')


@login_required
def resend_verification_view(request):
    profile = request.user.profile
    if profile.email_verified:
        messages.info(request, 'Your email is already verified.')
        return redirect('dashboard')
    key = f'resend_verify_{request.user.id}'
    last = cache.get(key)
    if last and timezone.now().timestamp() - float(last) < 120:
        messages.error(request, 'Please wait a couple of minutes before resending.')
    elif send_verification_email(request.user, request):
        cache.set(key, timezone.now().timestamp(), 300)
        messages.success(request, f'Verification link sent to {request.user.email}.')
    else:
        messages.error(request, 'Could not send the verification email right now. Try again later.')
    return redirect('dashboard')

@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('landing')
    return redirect('dashboard')
