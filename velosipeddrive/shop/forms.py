from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Category


class UserRegistrationForm(UserCreationForm):
    """Регистрация пользователя"""
    email = forms.EmailField()
    first_name = forms.CharField(max_length=100, required=False)
    
    class Meta:
        model = User
        fields = ('email', 'first_name', 'password1', 'password2')
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class SearchForm(forms.Form):
    """Поиск товаров"""
    q = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск товаров...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
