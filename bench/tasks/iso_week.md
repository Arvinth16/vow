# iso_week

`iso_week(year: int, month: int, day: int) -> list[int]`

Return `[iso_year, iso_week]` for the given Gregorian date under ISO 8601 week numbering.

- Inputs: a valid date with year between 1990 and 2030.
- ISO weeks start on Monday. Week 1 of an ISO year is the week that contains that year's first Thursday (equivalently, the week containing January 4). The ISO year of a date can therefore differ from its calendar year near January 1. Years have 52 or 53 ISO weeks.
- Do not use any date library you did not write yourself.

Examples: `iso_week(2021, 1, 3) == [2020, 53]`, `iso_week(2008, 12, 29) == [2009, 1]`, `iso_week(2026, 1, 1) == [2026, 1]`.
