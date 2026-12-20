"""glob_match(pattern, s): True if the whole string s matches the glob pattern.

Syntax (left to right):
  *  any sequence of characters, including empty
  ?  exactly one character
  [  starts a class if well formed: '[', optional '!', one or more chars, then
     the next ']'. Otherwise '[' is an ordinary character.
     Inside a class, 'x-y' is a code-point range; any other char (including a
     leading/trailing '-') matches itself.
  anything else matches itself.
"""


def _parse(pattern):
    """Turn the pattern into a list of tokens.

    Token kinds:
      ("star",)                  '*'
      ("any",)                   '?'
      ("lit", ch)                ordinary character
      ("class", negated, ranges) ranges is a list of (lo, hi) code points
    """
    tokens = []
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            tokens.append(("star",))
            i += 1
        elif ch == "?":
            tokens.append(("any",))
            i += 1
        elif ch == "[":
            close = pattern.find("]", i + 1)
            if close == -1:
                tokens.append(("lit", "["))
                i += 1
                continue
            body = pattern[i + 1:close]
            negated = body.startswith("!")
            if negated:
                body = body[1:]
            if body == "":
                # Nothing between '[' (and optional '!') and ']': ordinary '['.
                tokens.append(("lit", "["))
                i += 1
                continue
            ranges = []
            j = 0
            m = len(body)
            while j < m:
                if j + 2 < m and body[j + 1] == "-":
                    lo, hi = ord(body[j]), ord(body[j + 2])
                    ranges.append((lo, hi))  # lo > hi gives an empty range
                    j += 3
                else:
                    c = ord(body[j])
                    ranges.append((c, c))
                    j += 1
            tokens.append(("class", negated, ranges))
            i = close + 1
        else:
            tokens.append(("lit", ch))
            i += 1
    return tokens


def _token_matches(token, c):
    kind = token[0]
    if kind == "any":
        return True
    if kind == "lit":
        return c == token[1]
    # class
    _, negated, ranges = token
    code = ord(c)
    inside = False
    for lo, hi in ranges:
        if lo <= code <= hi:
            inside = True
            break
    return inside != negated


def glob_match(pattern: str, s: str) -> bool:
    tokens = _parse(pattern)
    nt = len(tokens)
    p = 0          # index into tokens
    k = 0          # index into s
    star_p = -1    # token index of the last '*' seen
    star_k = 0     # string index where that '*' started consuming

    ns = len(s)
    while k < ns:
        if p < nt and tokens[p][0] == "star":
            star_p = p
            star_k = k
            p += 1
        elif p < nt and _token_matches(tokens[p], s[k]):
            p += 1
            k += 1
        elif star_p != -1:
            # Backtrack: let the last '*' swallow one more character.
            star_k += 1
            k = star_k
            p = star_p + 1
        else:
            return False

    while p < nt and tokens[p][0] == "star":
        p += 1
    return p == nt
