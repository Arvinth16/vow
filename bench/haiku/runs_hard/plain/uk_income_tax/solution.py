"""Simplified UK income tax calculation.

uk_income_tax(income: int) -> int

All arithmetic is done in integers (or exact rationals scaled by 20) so that
the final floor-to-whole-pound is exact for every input.
"""

PERSONAL_ALLOWANCE = 12570
ALLOWANCE_TAPER_START = 100000
BASIC_BAND_TOP = 37700          # width of the 20% band
HIGHER_BAND_TOP = 125140        # taxable income threshold for the 45% band


def uk_income_tax(income: int) -> int:
    if isinstance(income, bool) or not isinstance(income, int):
        raise TypeError("income must be an int")
    if income < 0:
        raise ValueError("income must be >= 0")

    # Personal allowance, reduced by 1 for every 2 pounds above 100000.
    if income > ALLOWANCE_TAPER_START:
        reduction = (income - ALLOWANCE_TAPER_START) // 2  # floor, income > 100000
    else:
        reduction = 0
    allowance = max(0, PERSONAL_ALLOWANCE - reduction)

    taxable = max(0, income - allowance)

    # Bands on taxable income.
    band_20 = min(taxable, BASIC_BAND_TOP)
    band_40 = min(max(taxable - BASIC_BAND_TOP, 0), HIGHER_BAND_TOP - BASIC_BAND_TOP)
    band_45 = max(taxable - HIGHER_BAND_TOP, 0)

    # Exact total = band_20/5 + 2*band_40/5 + 9*band_45/20.
    # Scale by 20 to stay in integers: 4*band_20 + 8*band_40 + 9*band_45 over 20.
    scaled_total = 4 * band_20 + 8 * band_40 + 9 * band_45
    return scaled_total // 20  # round down to whole pound
