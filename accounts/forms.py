import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, CURRENCY_CHOICES, ROLE_CHOICES
from .states import NIGERIAN_STATES, STATE_CODES, area_in_state


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'your@email.com'}),
    )
    role = forms.ChoiceField(
        choices=ROLE_CHOICES, initial='both',
        widget=forms.RadioSelect(attrs={'class': 'text-[#0043ce] focus:ring-[#0043ce]'}),
        help_text="Do you provide services, need services, or both?",
    )
    profession = forms.ChoiceField(
        choices=UserProfile.PROFESSION_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'text-[#0043ce] focus:ring-[#0043ce]'}),
    )
    currency = forms.ChoiceField(choices=CURRENCY_CHOICES, initial='NGN')
    phone = forms.CharField(
        required=True, max_length=20,
        widget=forms.TextInput(attrs={
            'type': 'tel', 'placeholder': 'e.g. 0803 123 4567', 'autocomplete': 'tel',
        }),
        help_text="The number clients or workers can reach you on.",
    )
    years_of_experience = forms.IntegerField(
        required=False, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'placeholder': 'e.g. 5'}),
        help_text="How many years you've been doing this work.",
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3, 'placeholder': 'Short intro about you and your work (optional)',
        }),
        help_text="A short intro about you and your work.",
    )
    state = forms.ChoiceField(
        choices=[('', 'Select your state')] + list(NIGERIAN_STATES),
        error_messages={'required': 'Pick your home state so people can find you.'},
    )
    area = forms.CharField(
        required=True, max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Select your area first'}),
        error_messages={'required': 'Pick your home area.'},
    )
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'hp-field',
            'autocomplete': 'off',
            'tabindex': '-1',
            'aria-hidden': 'true',
        }),
        label='Website (leave blank)',
    )

    class Meta:
        model = User
        fields = ('email', 'role', 'profession', 'currency', 'phone',
                  'years_of_experience', 'bio', 'state', 'area',
                  'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        digits = re.sub(r'[\s\-\+\(\)\.]', '', phone)
        if not re.fullmatch(r'\d{10,15}', digits):
            raise forms.ValidationError('Enter a real phone number, e.g. 0803 123 4567.')
        return digits

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('This field should be left blank.')
        return self.cleaned_data.get('website', '')

    def clean_area(self):
        area = self.cleaned_data.get('area', '').strip()
        state = self.cleaned_data.get('state', '')
        if not area:
            raise forms.ValidationError('Pick your home area.')
        if state not in STATE_CODES or not area_in_state(state, area):
            raise forms.ValidationError('Pick an area that belongs to your home state.')
        return area

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.username = self.cleaned_data['email']
        if commit:
            user.save()
            profile = user.profile
            profile.role = self.cleaned_data['role']
            profile.profession = self.cleaned_data['profession']
            profile.currency = self.cleaned_data['currency']
            profile.phone = self.cleaned_data['phone']
            profile.years_of_experience = self.cleaned_data.get('years_of_experience')
            profile.bio = self.cleaned_data.get('bio', '')
            profile.state = self.cleaned_data['state']
            profile.area = self.cleaned_data['area']
            profile.save()
        return user
