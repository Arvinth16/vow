def bowling_score(rolls):
    try:
        rolls = list(rolls)
    except TypeError:
        return None
    for r in rolls:
        if not isinstance(r, int) or r < 0 or r > 10:
            return None
    n = len(rolls)
    i = 0
    total = 0
    for _ in range(9):
        if i >= n:
            return None
        if rolls[i] == 10:
            if i + 2 >= n:
                return None
            total += 10 + rolls[i + 1] + rolls[i + 2]
            i += 1
        else:
            if i + 1 >= n:
                return None
            s = rolls[i] + rolls[i + 1]
            if s > 10:
                return None
            if s == 10:
                if i + 2 >= n:
                    return None
                total += 10 + rolls[i + 2]
            else:
                total += s
            i += 2
    rest = rolls[i:]
    if not rest:
        return None
    if rest[0] == 10:
        if len(rest) != 3:
            return None
        if rest[1] != 10 and rest[1] + rest[2] > 10:
            return None
    else:
        if len(rest) < 2:
            return None
        s = rest[0] + rest[1]
        if s > 10:
            return None
        if s == 10:
            if len(rest) != 3:
                return None
        elif len(rest) != 2:
            return None
    return total + sum(rest)
