def process_ledger(events):
    bal = {}
    closed = set()
    out = []

    def amt(s):
        if s and all(c in "0123456789" for c in s):
            v = int(s)
            if v >= 1:
                return v
        return None

    for ev in events:
        t = ev.split(" ")
        cmd = t[0]
        M = "error: malformed"
        if cmd == "open" and len(t) == 3:
            a = amt(t[2])
            if a is None:
                out.append(M); continue
            n = t[1]
            if n in bal or n in closed:
                out.append("error: exists")
            else:
                bal[n] = a
                out.append("ok")
        elif cmd in ("deposit", "withdraw") and len(t) == 3:
            a = amt(t[2])
            if a is None:
                out.append(M); continue
            n = t[1]
            if n in closed:
                out.append("error: closed")
            elif n not in bal:
                out.append("error: unknown")
            elif cmd == "withdraw" and bal[n] < a:
                out.append("error: insufficient")
            else:
                bal[n] += a if cmd == "deposit" else -a
                out.append("ok")
        elif cmd == "transfer" and len(t) == 4:
            a = amt(t[3])
            if a is None:
                out.append(M); continue
            f, to = t[1], t[2]
            if (f not in bal and f not in closed) or (to not in bal and to not in closed):
                out.append("error: unknown")
            elif f in closed or to in closed:
                out.append("error: closed")
            elif f == to:
                out.append("error: self")
            elif bal[f] < a:
                out.append("error: insufficient")
            else:
                bal[f] -= a
                bal[to] += a
                out.append("ok")
        elif cmd == "close" and len(t) == 2:
            n = t[1]
            if n in closed:
                out.append("error: closed")
            elif n not in bal:
                out.append("error: unknown")
            elif bal[n] != 0:
                out.append("error: nonzero")
            else:
                del bal[n]
                closed.add(n)
                out.append("ok")
        else:
            out.append(M)
    for n in sorted(bal):
        out.append("%s=%d" % (n, bal[n]))
    return out
