from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import (
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

from .captcha import verify_session_captcha
from .models import User


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes to form widgets automatically."""

    def _style_fields(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.ClearableFileInput):
                widget.attrs.setdefault('class', 'form-control')
            else:
                widget.attrs.setdefault('class', 'form-control')


class UserRegistrationForm(BootstrapFormMixin, UserCreationForm):
    PUBLIC_ROLE_CHOICES = [
        (User.ROLE_USER, 'Attendee — Browse & Book Events'),
        (User.ROLE_ORGANIZER, 'Organizer — Create & Manage Events'),
    ]

    full_name = forms.CharField(
        max_length=150,
        required=True,
        label='Full Name',
    )
    email = forms.EmailField(required=True, label='Email Address')
    role = forms.ChoiceField(
        choices=PUBLIC_ROLE_CHOICES,
        initial=User.ROLE_USER,
        label='Account Type',
    )
    captcha = forms.CharField(
        max_length=10,
        required=True,
        label='CAPTCHA Verification',
    )

    class Meta:
        model = User
        fields = (
            'full_name',
            'email',
            'username',
            'role',
            'organization_name',
            'password1',
            'password2',
        )

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields['full_name'].widget.attrs['placeholder'] = 'e.g., Alex Rivera'
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['organization_name'].required = False
        self.fields['organization_name'].widget.attrs['placeholder'] = 'Optional (for organizers)'
        self.fields['captcha'].widget.attrs.update({
            'placeholder': 'Enter characters shown',
            'autocomplete': 'off',
        })

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_captcha(self):
        captcha_val = self.cleaned_data.get('captcha', '')
        if self.request is None or not verify_session_captcha(self.request, captcha_val):
            raise forms.ValidationError('Invalid or expired CAPTCHA code. Please try again.')
        return captcha_val

    def save(self, commit=True):
        user = super().save(commit=False)
        parts = self.cleaned_data['full_name'].strip().split(None, 1)
        user.first_name = parts[0] if parts else ''
        user.last_name = parts[1] if len(parts) > 1 else ''
        if commit:
            user.save()
        return user


class UserLoginForm(BootstrapFormMixin, forms.Form):
    identifier = forms.CharField(
        max_length=254,
        required=True,
        label='Email or Username',
    )
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput,
        label='Password',
    )
    captcha = forms.CharField(
        max_length=10,
        required=True,
        label='CAPTCHA Verification',
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields['identifier'].widget.attrs['placeholder'] = 'Enter your email or username'
        self.fields['password'].widget.attrs['placeholder'] = 'Enter your password'
        self.fields['captcha'].widget.attrs.update({
            'placeholder': 'Enter characters shown',
            'autocomplete': 'off',
        })

    def clean(self):
        cleaned_data = super().clean()
        captcha_val = cleaned_data.get('captcha', '')

        # Enforce CAPTCHA verification BEFORE authentication
        if self.request is None or not verify_session_captcha(self.request, captcha_val):
            self.add_error('captcha', 'Invalid or expired CAPTCHA code. Please try again.')
            return cleaned_data

        identifier = (cleaned_data.get('identifier') or '').strip()
        password = cleaned_data.get('password')

        if identifier and password:
            username = identifier
            if '@' in identifier:
                matched = User.objects.filter(email__iexact=identifier).first()
                if matched:
                    username = matched.username

            self.user_cache = authenticate(
                self.request,
                username=username,
                password=password,
            )
            if self.user_cache is None:
                raise forms.ValidationError('Invalid email/username or password.')
            if not self.user_cache.is_active:
                raise forms.ValidationError('This account is inactive.')

        return cleaned_data

    def get_user(self):
        return self.user_cache


class UserProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone',
            'organization_name',
            'bio',
            'avatar',
        )
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another account already uses this email address.')
        return email


class CustomPasswordResetForm(BootstrapFormMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'


class CustomSetPasswordForm(BootstrapFormMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
