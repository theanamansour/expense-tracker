from django import forms
from django.utils import timezone
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.forms import ModelForm
from .models import Expense


def add_bootstrap_classes(form):
    # gives every field of the form the Bootstrap look
    # (used for the login and register forms, whose fields come from Django)
    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_email(self):
        # two accounts cannot use the same email (not case sensitive)
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def validate_password_for_user(self, user, password_field_name='password1'):
        # Django shows "password too weak" errors under the confirmation field,
        # this shows them under the Password field instead, where the user typed it
        super().validate_password_for_user(user, password_field_name)


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)


class ExpenseForm(ModelForm):
    class Meta:
        model = Expense
        # category comes before description because the description example depends on it
        fields = ['category', 'description', 'amount', 'date']
        labels = {
            'amount': 'Amount',
            'category': 'Category',
            'description': 'Description',
            'date': 'Date',
        }
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 12.50', 'min': '0.01'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Gift'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
        }
        error_messages = {
            'amount': {
                'required': 'Please enter an amount.',
                'invalid': 'Please enter a number, e.g. 12.50',
                'min_value': 'The amount must be more than 0.',
                'max_digits': 'This amount is too big.',
                'max_whole_digits': 'This amount is too big.',
                'max_decimal_places': 'Use at most 2 decimal places, e.g. 12.50',
            },
            'category': {'required': 'Please choose a category.'},
            'description': {'required': 'Please enter a description.'},
            'date': {'required': 'Please choose a date.', 'invalid': 'Please enter a valid date.'},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].widget.attrs['max'] = timezone.localdate().isoformat()
        # friendlier first option than Django's "---------"
        self.fields['category'].choices = [('', 'Choose a category')] + Expense.CATEGORY_CHOICES


class FilterForm(forms.Form):
    category = forms.ChoiceField(choices=[('', 'All')] + Expense.CATEGORY_CHOICES, required=False, label='Category',
                                 widget=forms.Select(attrs={'class': 'form-select'}))
    start_date = forms.DateField(required=False, label='From',
                                 widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    end_date = forms.DateField(required=False, label='To',
                               widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    min_amount = forms.DecimalField(required=False, min_value=0, decimal_places=2, label='Min Amount',
                                    widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0'}))
    max_amount = forms.DecimalField(required=False, min_value=0, decimal_places=2, label='Max Amount',
                                    widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0'}))

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        min_amount = cleaned_data.get('min_amount')
        max_amount = cleaned_data.get('max_amount')

        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError('The "From" date must be before the "To" date.')
        if min_amount is not None and max_amount is not None and min_amount > max_amount:
            raise forms.ValidationError('Min Amount cannot be bigger than Max Amount.')
        return cleaned_data
