def _parse(p):
    toks = []
    i, n = 0, len(p)
    while i < n:
        c = p[i]
        if c == '*':
            if not toks or toks[-1][0] != '*':
                toks.append(('*',))
            i += 1
        elif c == '?':
            toks.append(('?',))
            i += 1
        elif c == '[':
            j = i + 1
            neg = False
            if j < n and p[j] == '!':
                neg = True
                j += 1
            k = p.find(']', j)
            if k == -1 or k == j:
                toks.append(('l', '['))
                i += 1
            else:
                body = p[j:k]
                items = []
                m = 0
                while m < len(body):
                    if m + 2 < len(body) and body[m + 1] == '-':
                        items.append((body[m], body[m + 2]))
                        m += 3
                    else:
                        items.append((body[m], body[m]))
                        m += 1
                toks.append(('c', neg, items))
                i = k + 1
        else:
            toks.append(('l', c))
            i += 1
    return toks


def _one(t, ch):
    if t[0] == '?':
        return True
    if t[0] == 'l':
        return t[1] == ch
    r = any(lo <= ch <= hi for lo, hi in t[2])
    return r != t[1]


def glob_match(pattern, s):
    toks = _parse(pattern)
    cur = {0}
    def close(st):
        out = set(st)
        for x in st:
            if x < len(toks) and toks[x][0] == '*':
                out.add(x + 1)
        return out
    cur = close(cur)
    for ch in s:
        nxt = set()
        for x in cur:
            if x >= len(toks):
                continue
            t = toks[x]
            if t[0] == '*':
                nxt.add(x)
            elif _one(t, ch):
                nxt.add(x + 1)
        cur = close(nxt)
        if not cur:
            return False
    return len(toks) in cur
