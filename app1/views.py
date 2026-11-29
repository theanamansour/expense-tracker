import datetime

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import get_default_password_validators
from django.core.exceptions import ValidationError
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import ExpenseForm, FilterForm, LoginForm, RegisterForm
from .models import Expense


def get_total(expenses):
    # adds up the amounts of the given expenses (0 if there are none)
    total = expenses.aggregate(total=Sum('amount'))['total']
    if total is None:
        total = 0
    return total


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


@require_POST
def check_register_field(request):
    # the register page calls this when the user leaves the username or email field,
    # so mistakes (like a taken username) show up right away and not only after submitting
    field = request.POST.get('field')
    if field not in ['username', 'email']:
        return JsonResponse({'errors': []})
    form = RegisterForm(request.POST)
    errors = form.errors.get(field, [])
    return JsonResponse({'errors': list(errors)})


@require_POST
def check_password(request):
    # the register page calls this while the user types a password,
    # it says which of Django's password rules are met and which are not
    password = request.POST.get('password1', '')
    user = User(username=request.POST.get('username', ''), email=request.POST.get('email', ''))
    rules = []
    for validator in get_default_password_validators():
        try:
            validator.validate(password, user)
            passed = True
        except ValidationError:
            passed = False
        rules.append({'text': validator.get_help_text(), 'passed': passed})
    return JsonResponse({'rules': rules})


def login_user(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            # go back to the page the user wanted before being asked to log in
            next_page = request.GET.get('next')
            if next_page and url_has_allowed_host_and_scheme(next_page, allowed_hosts={request.get_host()}):
                return redirect(next_page)
            return redirect('dashboard')
    else:
        form = LoginForm(request)
    return render(request, 'login.html', {'form': form})


def logout_user(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login')


@login_required
def profile(request):
    today = datetime.date.today()
    expenses = Expense.objects.filter(user=request.user)
    return render(request, 'profile.html', {
        'expense_count': expenses.count(),
        'total_spent': get_total(expenses.filter(date__lte=today)),
        'upcoming_total': get_total(expenses.filter(date__gt=today)),
    })


@login_required
def dashboard(request):
    today = datetime.date.today()
    all_expenses = Expense.objects.filter(user=request.user)
    # expenses dated after today are "upcoming": they are not counted in the totals until their date comes
    expenses = all_expenses.filter(date__lte=today)
    upcoming = all_expenses.filter(date__gt=today)
    this_month = expenses.filter(date__year=today.year, date__month=today.month)

    category_totals = []
    for category, label in Expense.CATEGORY_CHOICES:
        category_totals.append({
            'name': label,
            'this_month': get_total(this_month.filter(category=category)),
            'all_time': get_total(expenses.filter(category=category)),
        })

    recent_expenses = expenses.order_by('-date', '-id')[:5]

    # group the expenses by month, then count them and add up their amounts
    monthly_summary = expenses.annotate(month=TruncMonth('date')).values('month')
    monthly_summary = monthly_summary.annotate(total=Sum('amount'), count=Count('id')).order_by('-month')

    return render(request, 'dashboard.html', {
        'today': today,
        'month_total': get_total(this_month),
        'all_time_total': get_total(expenses),
        'category_totals': category_totals,
        'recent_expenses': recent_expenses,
        'monthly_summary': monthly_summary,
        'upcoming_expenses': upcoming.order_by('date', 'id'),
        'upcoming_total': get_total(upcoming),
        'month_upcoming_total': get_total(upcoming.filter(date__year=today.year, date__month=today.month)),
    })


@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expenseform = form.cleaned_data
            Expense.objects.create(
                user=request.user,
                amount=expenseform['amount'],
                category=expenseform['category'],
                description=expenseform['description'],
                date=expenseform['date'],
            )
            return redirect('expense_history')
    else:
        form = ExpenseForm()
    return render(request, 'add_expense.html', {'form': form})


@login_required
def expense_history(request):
    expenses = Expense.objects.filter(user=request.user)
    form = FilterForm(request.GET)

    if form.is_valid():
        filters = form.cleaned_data
        if filters['category']:
            expenses = expenses.filter(category=filters['category'])
        if filters['start_date']:
            expenses = expenses.filter(date__gte=filters['start_date'])
        if filters['end_date']:
            expenses = expenses.filter(date__lte=filters['end_date'])
        if filters['min_amount'] is not None:
            expenses = expenses.filter(amount__gte=filters['min_amount'])
        if filters['max_amount'] is not None:
            expenses = expenses.filter(amount__lte=filters['max_amount'])
    else:
        # the filters have a mistake, so show no expenses until it is fixed
        expenses = expenses.none()

    expenses = expenses.order_by('-date', '-id')
    today = datetime.date.today()
    return render(request, 'expense_history.html', {
        'form': form,
        'expenses': expenses,
        'total': get_total(expenses.filter(date__lte=today)),
        'upcoming_total': get_total(expenses.filter(date__gt=today)),
    })


@login_required
def edit_expense(request, expense_id):
    # user=request.user makes sure people can only edit their own expenses
    expense = get_object_or_404(Expense, id=expense_id, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('expense_history')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'edit_expense.html', {'form': form, 'expense': expense})


@login_required
def delete_expense(request, expense_id):
    expense = get_object_or_404(Expense, id=expense_id, user=request.user)
    if request.method == 'POST':
        expense.delete()
        return redirect('expense_history')
    return render(request, 'delete_expense.html', {'expense': expense})
