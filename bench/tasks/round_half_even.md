# round_half_even

`round_half_even(n: int, d: int) -> int`

Return the rational number `n / d` rounded to the nearest integer, with exact halves rounded to the nearest even integer (banker's rounding).

- Inputs: any integer `n` (may be negative); `d >= 1`.
- Use exact integer arithmetic, never floating point.

Examples: `round_half_even(5, 2) == 2`, `round_half_even(7, 2) == 4`, `round_half_even(-5, 2) == -2`, `round_half_even(2, 3) == 1`.
