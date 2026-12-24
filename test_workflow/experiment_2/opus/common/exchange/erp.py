"""Adapters used by the partner exchange service for Tryton 7.0."""
from decimal import Decimal, InvalidOperation
from types import SimpleNamespace as Record
from trytond.modules.currency.currency import Currency
from trytond.modules.product.uom import Uom


def decimal(value):
    try:
        d = Decimal(str(value))
    except (ValueError, InvalidOperation) as exc:
        raise ValueError('Expected a decimal value') from exc
    if not d.is_finite():
        raise ValueError('Nonfinite amount')
    return d


def money(value, step='0.01'):
    increment = decimal(step)
    if increment <= 0:
        raise ValueError('Expected a positive rounding increment')
    return Currency._round(decimal(value), increment, 'ROUND_HALF_EVEN')


def _units():
    scales = {
        'mass': {'g': '0.001', 'kg': '1', 't': '1000'},
        'length': {'mm': '0.001', 'cm': '0.01', 'm': '1', 'km': '1000'},
        'volume': {'ml': '0.001', 'l': '1'},
        'count': {'unit': '1', 'dozen': '12'},
    }
    result = {}
    for name, members in scales.items():
        category = Record(id=name, name=name)
        for key, scale in members.items():
            result[key] = Record(category=category, accurate_field='factor',
                                 factor=Decimal(scale))
    return result


UNITS = _units()


def quantity(value, source, target):
    try:
        a, b = UNITS[source], UNITS[target]
    except (KeyError, TypeError) as exc:
        raise ValueError('Unknown unit') from exc
    if a.category != b.category:
        raise ValueError('Incompatible units')
    return Uom.compute_qty(a, decimal(value), b, round=False)
