from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_expense_date(value):
    if value > timezone.localdate():
        raise ValidationError('Expense dates cannot be in the future.')
