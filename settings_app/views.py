from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from accounts.currencies import COUNTRY_CHOICES
from accounts.models import CURRENCY_CHOICES, BUSINESS_TYPE_CHOICES, LANGUAGE_CHOICES, ROLE_CHOICES, TRANSPORT_CHOICES, UserProfile
from accounts.states import NIGERIAN_STATES, STATE_AREAS, STATE_CODES, area_in_state

@login_required
def settings_view(request):
    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'update_profile':
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip()
            if username:
                if User.objects.exclude(id=request.user.id).filter(username=username).exists():
                    messages.error(request, 'Username already taken.')
                else:
                    request.user.username = username
                    request.user.save(update_fields=['username'])
                    messages.success(request, 'Username updated!')
            if email:
                if User.objects.exclude(id=request.user.id).filter(email=email).exists():
                    messages.error(request, 'Email already in use.')
                else:
                    request.user.email = email
                    request.user.save(update_fields=['email'])
                    messages.success(request, 'Email updated!')
            role = request.POST.get('role', '')
            valid_roles = dict(ROLE_CHOICES)
            if role in valid_roles:
                profile = request.user.profile
                if profile.role != role:
                    profile.role = role
                    profile.save(update_fields=['role'])
                    messages.success(request, f'Role updated to {valid_roles[role].split(" — ")[0]}.')
            profession = request.POST.get('profession', '')
            valid_professions = dict(UserProfile.PROFESSION_CHOICES)
            if profession in valid_professions:
                profile = request.user.profile
                if profile.profession != profession:
                    profile.profession = profession
                    profile.save(update_fields=['profession'])
                    messages.success(request, f'Profession updated to {valid_professions[profession]}.')
            country = request.POST.get('country', '')
            valid_countries = dict(COUNTRY_CHOICES)
            if country in valid_countries:
                profile = request.user.profile
                if profile.country != country:
                    profile.country = country
                    profile.save(update_fields=['country', 'currency'])
                    messages.success(request, f'Country set to {valid_countries[country]}. Your money follows.')
            transport = request.POST.get('transport', '')
            if transport in dict(TRANSPORT_CHOICES) and profile.transport != transport:
                profile.transport = transport
                profile.save(update_fields=['transport'])
                messages.success(request, f'Delivery transport set to {dict(TRANSPORT_CHOICES)[transport]}.')
            state = request.POST.get('state', '')
            if state in STATE_CODES and request.user.profile.state != state:
                profile = request.user.profile
                profile.state = state
                profile.save(update_fields=['state'])
                messages.success(request, f'Home state set to {state}.')
            area = request.POST.get('area', '').strip()
            if area:
                if not request.user.profile.state or not area_in_state(request.user.profile.state, area):
                    messages.error(request, 'Pick an area that belongs to your home state.')
                elif request.user.profile.area != area:
                    profile = request.user.profile
                    profile.area = area
                    profile.save(update_fields=['area'])
                    messages.success(request, f'Home area set to {area}.')
            elif request.user.profile.area:
                profile = request.user.profile
                profile.area = ''
                profile.save(update_fields=['area'])
                messages.success(request, 'Home area cleared.')
            phone = request.POST.get('phone', '').strip()
            if phone:
                if request.user.profile.phone != phone:
                    profile = request.user.profile
                    profile.phone = phone
                    profile.save(update_fields=['phone'])
                    messages.success(request, 'Phone number updated.')
            years_raw = request.POST.get('years_of_experience', '').strip()
            if years_raw:
                try:
                    years = int(years_raw)
                    valid_years = 0 <= years <= 100
                except (TypeError, ValueError):
                    valid_years = False
                if valid_years:
                    profile = request.user.profile
                    profile.years_of_experience = years
                    profile.save(update_fields=['years_of_experience'])
                    messages.success(request, 'Years of experience updated.')
            bio = request.POST.get('bio', '').strip()
            if bio and request.user.profile.bio != bio:
                profile = request.user.profile
                profile.bio = bio
                profile.save(update_fields=['bio'])
                messages.success(request, 'Bio updated.')
        elif action == 'update_business_type':
            bt = request.POST.get('business_type', '')
            valid = dict(BUSINESS_TYPE_CHOICES)
            if bt in valid:
                profile = request.user.profile
                profile.business_type = bt
                profile.save(update_fields=['business_type'])
                request.session['business_type_chosen'] = True
                messages.success(request, f'Business type updated to {valid[bt]}.')
            else:
                messages.error(request, 'Invalid business type selected.')
        elif action == 'update_currency':
            currency = request.POST.get('currency')
            if currency and any(c[0] == currency for c in CURRENCY_CHOICES):
                profile = request.user.profile
                profile.currency = currency
                profile.save(update_fields=['currency'])
                messages.success(request, f'Currency updated to {dict(CURRENCY_CHOICES).get(currency, currency)}')
        elif action == 'update_language':
            language = request.POST.get('language')
            if language and any(l[0] == language for l in LANGUAGE_CHOICES):
                profile = request.user.profile
                profile.language = language
                profile.save(update_fields=['language'])
                messages.success(request, f'Language set to {dict(LANGUAGE_CHOICES).get(language, language)}.')
            else:
                messages.error(request, 'Invalid language selected.')
        return redirect('settings')

    profile = request.user.profile
    return render(request, 'settings/index.html', {
        'currency_choices': CURRENCY_CHOICES,
        'currency_code': profile.currency,
        'country_choices': COUNTRY_CHOICES,
        'country': profile.country,
        'language_choices': LANGUAGE_CHOICES,
        'language': profile.language,
        'user_profession': profile.profession,
        'profession_choices': UserProfile.PROFESSION_CHOICES,
        'role_choices': ROLE_CHOICES,
        'role': profile.role,
        'business_type_choices': BUSINESS_TYPE_CHOICES,
        'business_type': profile.business_type,
        'transport_choices': TRANSPORT_CHOICES,
        'transport': profile.transport,
        'state_choices': NIGERIAN_STATES,
        'state': profile.state,
        'state_areas': STATE_AREAS,
        'area': profile.area,
        'phone': profile.phone,
        'years_of_experience': profile.years_of_experience,
        'bio': profile.bio,
        'latitude': profile.latitude,
        'longitude': profile.longitude,
        'trial_uses_remaining': getattr(profile, 'trial_uses_remaining', 3),
    })
