"""Strict dotted-decimal IPv4 validation."""

_DIGITS = frozenset("0123456789")


def ipv4_strict(s: str) -> bool:
    if not isinstance(s, str):
        return False
    parts = s.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not 1 <= len(part) <= 3:
            return False
        if not all(ch in _DIGITS for ch in part):
            return False
        if len(part) > 1 and part[0] == "0":
            return False
        if int(part) > 255:
            return False
    return True
