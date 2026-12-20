# format_cents

`format_cents(cents: int) -> str`

Format an amount given in integer cents as a string with a minus sign for negative amounts, comma thousands separators in the whole part, a dot, and exactly two decimal digits.

- Inputs: any integer.

Examples: `format_cents(0) == "0.00"`, `format_cents(-5) == "-0.05"`, `format_cents(100000) == "1,000.00"`, `format_cents(-123456789) == "-1,234,567.89"`.
