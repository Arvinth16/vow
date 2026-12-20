def add_months(year: int, month: int, day: int, k: int) -> list[int]:
    t = year * 12 + (month - 1) + k
    y, m = divmod(t, 12)
    m += 1
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    dim = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return [y, m, min(day, dim)]
