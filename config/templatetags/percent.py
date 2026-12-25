from django import template
from django.utils.translation import get_language

register = template.Library()


@register.filter
def percent(value):
    """Turkish writes the sign before the number, English after it."""
    return f"%{value}" if get_language().startswith("tr") else f"{value}%"
