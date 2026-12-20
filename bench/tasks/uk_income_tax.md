# uk_income_tax

`uk_income_tax(income: int) -> int`

Compute income tax in whole pounds under these (simplified) rules.

- Input: `income >= 0`, in whole pounds.
- Personal allowance is 12570, reduced by 1 for every 2 pounds of income above 100000: the reduction is `floor((income - 100000) / 2)` when income is above 100000. The allowance never goes below 0.
- Taxable income is `income - allowance` (never below 0).
- Taxable income is taxed in bands: the first 37700 at 20%; the part from 37700 up to 125140 at 40%; the part above 125140 at 45%.
- Add the band amounts exactly, then round the total down to a whole pound.

Examples: `uk_income_tax(12570) == 0`, `uk_income_tax(50270) == 7540`, `uk_income_tax(150000) == 53703`.
