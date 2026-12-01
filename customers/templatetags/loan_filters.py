from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def inr(value):
    """Format a number in Indian numbering style with Rupee symbol."""
    if value is None or value == '':
        return '—'
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)

    negative = amount < 0
    amount = abs(amount)
    rounded = amount.quantize(Decimal('1')) if amount == amount.to_integral_value() else amount.quantize(Decimal('0.01'))
    parts = f'{rounded}'.split('.')
    int_part = parts[0]
    dec_part = f'.{parts[1]}' if len(parts) > 1 and parts[1] != '00' else ''

    if len(int_part) > 3:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ','.join(groups) + ',' + last_three
    else:
        formatted = int_part

    prefix = '-₹' if negative else '₹'
    return f'{prefix}{formatted}{dec_part}'


@register.filter
def amount_words(value):
    """Convert an amount into Indian-system words for rupees and paise."""
    if value is None or value == '':
        return ''
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return ''

    ones = [
        'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven',
        'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen',
        'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen',
    ]
    tens = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']

    def under_thousand(number):
        if number < 20:
            return ones[number]
        if number < 100:
            return tens[number // 10] + (' ' + ones[number % 10] if number % 10 else '')
        return ones[number // 100] + ' hundred' + (
            ' ' + under_thousand(number % 100) if number % 100 else ''
        )

    def number_to_words(number):
        if number >= 10000000:
            return number_to_words(number // 10000000) + ' crore' + (
                ' ' + number_to_words(number % 10000000) if number % 10000000 else ''
            )
        if number >= 100000:
            return number_to_words(number // 100000) + ' lakh' + (
                ' ' + number_to_words(number % 100000) if number % 100000 else ''
            )
        if number >= 1000:
            return number_to_words(number // 1000) + ' thousand' + (
                ' ' + number_to_words(number % 1000) if number % 1000 else ''
            )
        return under_thousand(number)

    negative = amount < 0
    absolute = abs(amount)
    rupees = int(absolute)
    paise = int((absolute - rupees) * 100)
    words = ('minus ' if negative else '') + 'Rupees ' + number_to_words(rupees)
    if paise:
        words += ' and ' + number_to_words(paise) + ' paise'
    return words + ' only'


@register.filter
def status_slug(value):
    """Convert status text into a CSS class suffix."""
    if not value:
        return 'default'
    return value.lower().replace(' ', '-')
