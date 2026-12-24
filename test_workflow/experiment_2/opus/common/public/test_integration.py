import unittest
from decimal import Decimal
from exchange.erp import quantity, money


class Integration(unittest.TestCase):
    def test_erp_precision(self):
        self.assertEqual(money('12.125', '.05'), Decimal('12.10'))
        self.assertEqual(money('12.175', '.05'), Decimal('12.20'))
        self.assertEqual(quantity(1200, 'g', 'kg'), Decimal('1.2'))
        self.assertEqual(quantity(2, 'dozen', 'unit'), Decimal(24))
        with self.assertRaises(ValueError):
            quantity(0, 'kg', 'm')
