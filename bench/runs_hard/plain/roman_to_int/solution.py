import re

_VAL = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
_PAT = re.compile(r'M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})')


def roman_to_int(s):
    if not isinstance(s, str) or not s or not _PAT.fullmatch(s):
        return None
    total = 0
    for i, ch in enumerate(s):
        v = _VAL[ch]
        if i + 1 < len(s) and _VAL[s[i + 1]] > v:
            total -= v
        else:
            total += v
    return total
