def lower_bound(xs, target):
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo
