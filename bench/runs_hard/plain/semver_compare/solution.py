def semver_compare(a: str, b: str) -> int:
    def parse(v):
        v = v.split('+', 1)[0]
        pre = None
        if '-' in v:
            v, pre = v.split('-', 1)
        core = tuple(int(x) for x in v.split('.'))
        return core, (pre.split('.') if pre is not None else None)

    def cmp(x, y):
        return (x > y) - (x < y)

    ca, pa = parse(a)
    cb, pb = parse(b)
    if ca != cb:
        return cmp(ca, cb)
    if pa is None and pb is None:
        return 0
    if pa is None:
        return 1
    if pb is None:
        return -1
    for x, y in zip(pa, pb):
        xn, yn = x.isdigit(), y.isdigit()
        if xn and yn:
            if int(x) != int(y):
                return cmp(int(x), int(y))
        elif xn:
            return -1
        elif yn:
            return 1
        elif x != y:
            return cmp(x, y)
    return cmp(len(pa), len(pb))
