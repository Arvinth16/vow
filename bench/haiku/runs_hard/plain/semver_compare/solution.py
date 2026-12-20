"""Semantic Versioning 2.0.0 precedence comparison."""


def _cmp(x, y):
    return (x > y) - (x < y)


def _parse(version):
    # BUILD metadata is ignored entirely; strip it first since it may contain '-'.
    core_pre = version.split("+", 1)[0]
    if "-" in core_pre:
        core, pre = core_pre.split("-", 1)
        prerelease = pre.split(".")
    else:
        core = core_pre
        prerelease = None
    major, minor, patch = (int(p) for p in core.split("."))
    return (major, minor, patch), prerelease


def _cmp_identifier(a, b):
    a_num = a.isdigit()
    b_num = b.isdigit()
    if a_num and b_num:
        return _cmp(int(a), int(b))
    if a_num != b_num:
        # numeric identifiers have lower precedence than non-numeric ones
        return -1 if a_num else 1
    return _cmp(a, b)


def _cmp_prerelease(a, b):
    for x, y in zip(a, b):
        c = _cmp_identifier(x, y)
        if c:
            return c
    return _cmp(len(a), len(b))


def semver_compare(a: str, b: str) -> int:
    core_a, pre_a = _parse(a)
    core_b, pre_b = _parse(b)
    c = _cmp(core_a, core_b)
    if c:
        return c
    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1
    return _cmp_prerelease(pre_a, pre_b)
