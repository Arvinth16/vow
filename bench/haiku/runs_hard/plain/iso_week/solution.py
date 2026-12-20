"""ISO 8601 week-date calculation without any external date library.

Days are counted from 1970-01-01 (day 0) using the proleptic Gregorian
calendar (Howard Hinnant's civil-date algorithm).
"""


def _days_from_civil(year: int, month: int, day: int) -> int:
    """Return the number of days from 1970-01-01 to the given date."""
    y = year - 1 if month <= 2 else year
    era = y // 400
    yoe = y - era * 400
    mp = month + 9 if month <= 2 else month - 3
    doy = (153 * mp + 2) // 5 + day - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _year_start(year: int) -> int:
    return _days_from_civil(year, 1, 1)


def iso_week(year: int, month: int, day: int) -> list[int]:
    """Return [iso_year, iso_week] for the Gregorian date year-month-day."""
    days = _days_from_civil(year, month, day)
    # Monday = 0 ... Sunday = 6. 1970-01-01 was a Thursday (= 3).
    weekday = (days + 3) % 7
    # The Thursday of this ISO week determines the ISO year and week number.
    thursday = days - weekday + 3

    # Find the Gregorian year containing that Thursday.
    iso_year = year
    if thursday < _year_start(year):
        iso_year = year - 1
    elif thursday >= _year_start(year + 1):
        iso_year = year + 1

    week = (thursday - _year_start(iso_year)) // 7 + 1
    return [iso_year, week]
