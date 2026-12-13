from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


class LoginForm(AuthenticationForm):
    """Login con email en lugar de username"""
    username = forms.EmailField(
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={
            'placeholder': 'tu@correo.com',
            'class': 'w-full pl-xl pr-base py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'w-full pl-xl pr-xl py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )


class RegisterForm(UserCreationForm):
    """Registro con email y nombre"""
    email = forms.EmailField(
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={
            'placeholder': 'tu@correo.com',
            'class': 'w-full pl-xl pr-base py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )
    first_name = forms.CharField(
        label='Nombre completo',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ej. Carlos Mendoza',
            'class': 'w-full pl-xl pr-base py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )
    username = forms.CharField(
        label='Usuario',
        widget=forms.TextInput(attrs={
            'placeholder': 'Ej. carlosm',
            'class': 'w-full pl-xl pr-base py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )
    password1 = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'w-full pl-xl pr-xl py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )
    password2 = forms.CharField(
        label='Confirmar',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'w-full pl-xl pr-base py-md rounded-md bg-surface-container-high border border-outline-variant text-on-surface placeholder:text-outline font-body text-body-md focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none transition-colors',
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'password1', 'password2']