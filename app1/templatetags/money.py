from django import template
from django.template.defaultfilters import floatformat

register = template.Library()


@register.filter
def money(amount):
    # shows an amount in dollars, with commas between the thousands, e.g. $1,234.50
    if amount is None:
        amount = 0
    return '$' + floatformat(amount, '2g')
