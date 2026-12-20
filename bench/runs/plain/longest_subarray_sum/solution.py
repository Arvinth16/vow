def longest_subarray_sum(xs, k):
    first = {0: 0}
    s = 0
    best = 0
    for i, x in enumerate(xs, 1):
        s += x
        j = first.get(s - k)
        if j is not None and i - j > best:
            best = i - j
        if s not in first:
            first[s] = i
    return best
