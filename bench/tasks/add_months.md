# add_months

`add_months(year: int, month: int, day: int, k: int) -> list[int]`

Add `k` calendar months (`k` may be negative or zero) to the date `year-month-day` and return `[year, month, day]`. If the original day does not exist in the resulting month, use the last day of that month.

- Inputs: a valid Gregorian date with year between 1900 and 2100; `-40 <= k <= 40`.
- Leap years: divisible by 4, except years divisible by 100 that are not divisible by 400.

Examples: `add_months(2024, 1, 31, 1) == [2024, 2, 29]`, `add_months(2023, 1, 31, 1) == [2023, 2, 28]`, `add_months(2024, 3, 15, -15) == [2022, 12, 15]`.
