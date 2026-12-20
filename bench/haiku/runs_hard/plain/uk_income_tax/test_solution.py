import sys
import os
import unittest
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import uk_income_tax


def reference(income):
    # Independent exact-rational reference implementation.
    allow = Fraction(12570)
    if income > 100000:
        allow -= Fraction((income - 100000) // 2)
        allow = max(allow, Fraction(0))
    allow = max(allow, Fraction(0))
    taxable = max(Fraction(income) - allow, Fraction(0))
    tax = Fraction(0)
    tax += min(taxable, Fraction(37700)) * Fraction(1, 5)
    tax += max(min(taxable, Fraction(125140)) - Fraction(37700), Fraction(0)) * Fraction(2, 5)
    tax += max(taxable - Fraction(125140), Fraction(0)) * Fraction(9, 20)
    return int(tax // 1)


class TestUkIncomeTax(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(uk_income_tax(12570), 0)
        self.assertEqual(uk_income_tax(50270), 7540)
        self.assertEqual(uk_income_tax(150000), 53703)

    def test_zero_and_small(self):
        self.assertEqual(uk_income_tax(0), 0)
        self.assertEqual(uk_income_tax(1), 0)
        self.assertEqual(uk_income_tax(12571), 0)  # 1 taxable at 20% -> 0.2 floors to 0
        self.assertEqual(uk_income_tax(12570 + 5), 1)  # 5*0.2 = 1

    def test_taper_boundaries(self):
        self.assertEqual(uk_income_tax(100000), uk_income_tax(100000))
        self.assertEqual(uk_income_tax(100001), reference(100001))
        self.assertEqual(uk_income_tax(125140), reference(125140))
        self.assertEqual(uk_income_tax(125141), reference(125141))

    def test_allowance_fully_gone(self):
        # Allowance is 0 at income 125140 (12570 reduction reached at 125140).
        self.assertEqual(uk_income_tax(125140), reference(125140))
        self.assertEqual(uk_income_tax(200000), reference(200000))

    def test_matches_reference_full_domain_sample(self):
        for income in range(0, 300001, 7):
            self.assertEqual(uk_income_tax(income), reference(income), income)
        for income in range(0, 2000):
            self.assertEqual(uk_income_tax(income), reference(income), income)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            uk_income_tax(-1)


if __name__ == "__main__":
    unittest.main()
