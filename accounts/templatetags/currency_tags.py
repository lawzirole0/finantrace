from django import template
from ..currencies import CURRENCY_SYMBOLS, format_currency
import re

register = template.Library()

@register.filter
def currency(value, currency_code='NGN'):
    return format_currency(value, currency_code)

@register.filter
def curr_symbol(currency_code):
    return CURRENCY_SYMBOLS.get(currency_code, '₦')

@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None

@register.filter
def wa(phone):
    if phone and re.fullmatch(r'0\d{10}', str(phone)):
        return f'https://wa.me/234{phone[1:]}'
    return ''
