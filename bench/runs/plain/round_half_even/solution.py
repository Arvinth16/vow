def round_half_even(n: int, d: int) -> int:
    q, r = divmod(n, d)  # floor division, 0 <= r < d
    twice = 2 * r
    if twice > d or (twice == d and q % 2 == 1):
        q += 1
    return q
