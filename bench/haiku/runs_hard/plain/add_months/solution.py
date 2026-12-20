def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_month(year: int, month: int) -> int:
    if month == 2:
        return 29 if _is_leap(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def add_months(year: int, month: int, day: int, k: int) -> list[int]:
    """Add k calendar months to year-month-day, clamping the day to the
    last day of the resulting month when necessary."""
    total = year * 12 + (month - 1) + k
    new_year, new_month0 = divmod(total, 12)  # floor division handles negatives
    new_month = new_month0 + 1
    new_day = min(day, _days_in_month(new_year, new_month))
    return [new_year, new_month, new_day]
