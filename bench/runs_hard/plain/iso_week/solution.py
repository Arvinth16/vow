def _leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _days_before_year(y):
    # days from 0001-01-01 to y-01-01
    p = y - 1
    return p * 365 + p // 4 - p // 100 + p // 400


def _ordinal(y, m, d):
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    n = cum[m - 1] + d
    if m > 2 and _leap(y):
        n += 1
    return n


def _weekday(y, m, d):
    # Monday=0; 0001-01-01 is Monday
    return (_days_before_year(y) + _ordinal(y, m, d) - 1) % 7


def _weeks_in_year(y):
    jan1 = _weekday(y, 1, 1)  # Mon=0, Thu=3
    if jan1 == 3 or (jan1 == 2 and _leap(y)):
        return 53
    return 52


def iso_week(year, month, day):
    wd = _weekday(year, month, day)
    n = _ordinal(year, month, day)
    w = (n - (wd + 1) + 10) // 7
    if w < 1:
        return [year - 1, _weeks_in_year(year - 1)]
    if w > _weeks_in_year(year):
        return [year + 1, 1]
    return [year, w]
