import re

_RE = re.compile(r'(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?', re.ASCII)


def parse_duration(s):
    m = _RE.fullmatch(s)
    if m is None or not any(g is not None for g in m.groups()):
        return None
    h, mi, se = (int(g) if g is not None else 0 for g in m.groups())
    return h * 3600 + mi * 60 + se
