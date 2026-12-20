import sys

_DIGITS = frozenset("0123456789")


def _parse_amount(token):
    """Return the integer value of an AMOUNT token, or None if malformed.

    A valid AMOUNT is one or more ASCII digits with value >= 1.
    """
    if not token or any(c not in _DIGITS for c in token):
        return None
    stripped = token.lstrip("0")
    if not stripped:
        return None
    return int(stripped)


def process_ledger(events: list[str]) -> list[str]:
    # Very long digit strings would otherwise hit Python's int-conversion limit.
    has_limit = hasattr(sys, "set_int_max_str_digits")
    if has_limit:
        old_limit = sys.get_int_max_str_digits()
        sys.set_int_max_str_digits(0)
    try:
        return _run(events)
    finally:
        if has_limit:
            sys.set_int_max_str_digits(old_limit)


def _run(events):
    balances = {}   # currently open accounts -> balance
    seen = set()    # every name ever opened (open or closed)
    closed = set()  # names that have been closed
    results = []

    for event in events:
        tokens = event.split(" ")
        cmd = tokens[0]
        n = len(tokens)

        # Shape and AMOUNT validation comes first; malformed changes nothing.
        if cmd == "open" or cmd == "deposit" or cmd == "withdraw":
            if n != 3:
                results.append("error: malformed")
                continue
            amount = _parse_amount(tokens[2])
            if amount is None:
                results.append("error: malformed")
                continue
            name = tokens[1]

            if cmd == "open":
                if name in seen:
                    results.append("error: exists")
                else:
                    seen.add(name)
                    balances[name] = amount
                    results.append("ok")
            elif cmd == "deposit":
                if name in closed:
                    results.append("error: closed")
                elif name not in seen:
                    results.append("error: unknown")
                else:
                    balances[name] += amount
                    results.append("ok")
            else:  # withdraw
                if name in closed:
                    results.append("error: closed")
                elif name not in seen:
                    results.append("error: unknown")
                elif balances[name] < amount:
                    results.append("error: insufficient")
                else:
                    balances[name] -= amount
                    results.append("ok")

        elif cmd == "transfer":
            if n != 4:
                results.append("error: malformed")
                continue
            amount = _parse_amount(tokens[3])
            if amount is None:
                results.append("error: malformed")
                continue
            src, dst = tokens[1], tokens[2]

            if src not in seen or dst not in seen:
                results.append("error: unknown")
            elif src in closed or dst in closed:
                results.append("error: closed")
            elif src == dst:
                results.append("error: self")
            elif balances[src] < amount:
                results.append("error: insufficient")
            else:
                balances[src] -= amount
                balances[dst] += amount
                results.append("ok")

        elif cmd == "close":
            if n != 2:
                results.append("error: malformed")
                continue
            name = tokens[1]

            if name in closed:
                results.append("error: closed")
            elif name not in seen:
                results.append("error: unknown")
            elif balances[name] != 0:
                results.append("error: nonzero")
            else:
                del balances[name]
                closed.add(name)
                results.append("ok")

        else:
            results.append("error: malformed")

    for name in sorted(balances):
        results.append(f"{name}={balances[name]}")
    return results
