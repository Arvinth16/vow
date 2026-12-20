"""Reference implementations and hidden test generators for the Vow benchmark.

Agents never see this file. Each task has: a reference function, explicit edge cases, and a
seeded random input generator restricted to the task's stated input domain.
"""
from __future__ import annotations

import bisect
import random
import re


def allocate(total, weights):
    W = sum(weights)
    base = [total * w // W for w in weights]
    rem = [total * w % W for w in weights]
    left = total - sum(base)
    for i in sorted(range(len(weights)), key=lambda i: (-rem[i], i))[:left]:
        base[i] += 1
    return base


def round_half_even(n, d):
    q, r = divmod(n, d)
    if 2 * r > d:
        return q + 1
    if 2 * r < d:
        return q
    return q if q % 2 == 0 else q + 1


def compare_versions(a, b):
    x = [int(p) for p in a.split(".")]
    y = [int(p) for p in b.split(".")]
    n = max(len(x), len(y))
    x += [0] * (n - len(x))
    y += [0] * (n - len(y))
    return (x > y) - (x < y)


def lower_bound(xs, target):
    return bisect.bisect_left(xs, target)


def longest_subarray_sum(xs, k):
    first = {0: -1}
    s = best = 0
    for i, x in enumerate(xs):
        s += x
        if s - k in first:
            best = max(best, i - first[s - k])
        if s not in first:
            first[s] = i
    return best


def spiral_order(rows, cols):
    out = []
    top, bot, left, right = 0, rows - 1, 0, cols - 1
    while top <= bot and left <= right:
        for c in range(left, right + 1):
            out.append(top * cols + c)
        for r in range(top + 1, bot + 1):
            out.append(r * cols + right)
        if top < bot:
            for c in range(right - 1, left - 1, -1):
                out.append(bot * cols + c)
        if left < right:
            for r in range(bot - 1, top, -1):
                out.append(r * cols + left)
        top, bot, left, right = top + 1, bot - 1, left + 1, right - 1
    return out


def next_permutation(xs):
    a = list(xs)
    i = len(a) - 2
    while i >= 0 and a[i] >= a[i + 1]:
        i -= 1
    if i < 0:
        return sorted(a)
    j = len(a) - 1
    while a[j] <= a[i]:
        j -= 1
    a[i], a[j] = a[j], a[i]
    a[i + 1:] = reversed(a[i + 1:])
    return a


def parse_duration(s):
    if s == "":
        return None
    m = re.fullmatch(r"(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?", s)
    if not m:
        return None
    h, mi, se = (int(g) if g else 0 for g in m.groups())
    return h * 3600 + mi * 60 + se


def shipping_cost(weight_grams, express):
    w = weight_grams
    if w <= 500:
        c = 499
    elif w <= 2000:
        c = 499 + 150 * (-(-(w - 500) // 250))
    else:
        c = 1399 + 100 * (-(-(w - 2000) // 1000))
    if express:
        c = c * 2 + 300
    return min(c, 9999)


def normalize_path(p):
    absolute = p.startswith("/")
    out = []
    for seg in p.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if out and out[-1] != "..":
                out.pop()
            elif not absolute:
                out.append("..")
            continue
        out.append(seg)
    if absolute:
        return "/" + "/".join(out)
    return "/".join(out) or "."


# ---------------------------------------------------------------- inputs

def gen_allocate(r):
    return (r.randint(0, 10000), [r.randint(1, 10) for _ in range(r.randint(1, 6))])


def gen_round(r):
    d = r.randint(1, 20)
    n = r.choice([r.randint(-1000, 1000), d * r.randint(-50, 50) + (d // 2 if d % 2 == 0 else 0)])
    return (n, d)


def gen_versions(r):
    def v():
        parts = []
        for _ in range(r.randint(1, 4)):
            n = str(r.randint(0, 12))
            parts.append(("0" + n) if r.random() < 0.2 else n)
        return ".".join(parts)
    a = v()
    b = r.choice([v(), a, a + ".0", a + ".0.0", a.replace("1", "01", 1)])
    return (a, b)


def gen_lower(r):
    xs = sorted(r.randint(-5, 5) for _ in range(r.randint(0, 10)))
    return (xs, r.randint(-7, 7))


def gen_subarray(r):
    return ([r.randint(-5, 5) for _ in range(r.randint(0, 12))], r.randint(-6, 6))


def gen_spiral(r):
    return (r.randint(0, 6), r.randint(0, 6))


def gen_perm(r):
    return ([r.randint(0, 3) for _ in range(r.randint(0, 6))],)


def gen_duration(r):
    if r.random() < 0.5:
        parts = ""
        for unit in "hms":
            if r.random() < 0.6:
                parts += str(r.randint(0, 120)).zfill(r.choice([1, 1, 2, 3])) + unit
        return (parts,)
    return ("".join(r.choice("0123456789hmshms x-.") for _ in range(r.randint(0, 7))),)


def gen_shipping(r):
    w = r.choice([r.randint(1, 20000), r.choice([1, 499, 500, 501, 750, 751, 1999, 2000, 2001, 3000, 3001,
                                                    5000, 9999, 10000, 20000, 40000, 100000])])
    return (w, r.random() < 0.5)


def gen_path(r):
    segs = [r.choice(["a", "b", "c", "..", ".", "", "dir"]) for _ in range(r.randint(0, 7))]
    return (("/" if r.random() < 0.5 else "") + "/".join(segs),)


TASKS = {
    "allocate": (allocate, gen_allocate, [(0, [1]), (100, [1, 1, 1]), (10, [3]), (1, [1, 1]), (7, [1, 2, 3]),
                                          (5, [2, 2]), (99, [1, 1, 1, 1, 1, 1])]),
    "round_half_even": (round_half_even, gen_round, [(5, 2), (-5, 2), (7, 2), (-7, 2), (1, 3), (-1, 3), (2, 3),
                                                     (0, 1), (-3, 6), (3, 6), (9, 6), (-9, 6), (15, 10), (25, 10)]),
    "compare_versions": (compare_versions, gen_versions, [("1.0", "1"), ("1.01", "1.1"), ("1.10", "1.9"),
                                                          ("0.0.1", "0"), ("2", "10"), ("1.0.0", "1.0.0")]),
    "lower_bound": (lower_bound, gen_lower, [([], 3), ([1, 1, 1], 1), ([1, 2, 2, 3], 2), ([1, 2, 3], 4),
                                             ([1, 2, 3], 0), ([5], 5)]),
    "longest_subarray_sum": (longest_subarray_sum, gen_subarray, [([], 0), ([1, -1, 5, -2, 3], 3),
                                                                  ([-2, -1, 2, 1], 1), ([0, 0, 0], 0),
                                                                  ([1, 2, 3], 7), ([3], 3)]),
    "spiral_order": (spiral_order, gen_spiral, [(0, 0), (0, 3), (3, 0), (1, 1), (1, 4), (4, 1), (2, 2),
                                                (3, 3), (3, 4), (4, 3)]),
    "next_permutation": (next_permutation, gen_perm, [([],), ([1],), ([1, 2, 3],), ([3, 2, 1],), ([1, 1, 5],),
                                                      ([1, 5, 1],), ([2, 2, 2],)]),
    "parse_duration": (parse_duration, gen_duration, [("",), ("1h30m",), ("45s",), ("2h",), ("1h0m5s",),
                                                      ("30m1h",), ("1h1h",), ("h",), ("1.5h",), ("-1s",),
                                                      ("01m",), ("90m",), ("1h 30m",), ("0s",), ("1m2",)]),
    "shipping_cost": (shipping_cost, gen_shipping, [(1, False), (500, False), (501, False), (750, False),
                                                    (751, False), (2000, False), (2001, False), (3000, True),
                                                    (100000, False), (100000, True), (19999, True)]),
    "normalize_path": (normalize_path, gen_path, [("",), ("/",), ("/../a",), ("../../a",), ("a/./b/../c",),
                                                  ("//a//b/",), ("a/..",), ("/a/b/../../..",), ("./",),
                                                  ("a/../../b",), ("../a/..",)]),
}


# ================================================================ hard set

import datetime as _dt


def semver_compare(a, b):
    def parse(v):
        v = v.split("+", 1)[0]
        core, _, pre = v.partition("-")
        return tuple(int(x) for x in core.split(".")), (pre.split(".") if pre else None)
    (ca, pa), (cb, pb) = parse(a), parse(b)
    if ca != cb:
        return -1 if ca < cb else 1
    if pa is None and pb is None:
        return 0
    if pa is None:
        return 1
    if pb is None:
        return -1
    for x, y in zip(pa, pb):
        if x == y:
            continue
        xn, yn = x.isdigit(), y.isdigit()
        if xn and yn:
            return -1 if int(x) < int(y) else 1
        if xn:
            return -1
        if yn:
            return 1
        return -1 if x < y else 1
    if len(pa) == len(pb):
        return 0
    return -1 if len(pa) < len(pb) else 1


def _days_in(y, m):
    if m == 2:
        return 29 if (y % 4 == 0 and y % 100 != 0) or y % 400 == 0 else 28
    return 30 if m in (4, 6, 9, 11) else 31


def add_months(y, m, d, k):
    t = y * 12 + (m - 1) + k
    ny, nm = divmod(t, 12)
    nm += 1
    return [ny, nm, min(d, _days_in(ny, nm))]


def iso_week(y, m, d):
    iy, w, _ = _dt.date(y, m, d).isocalendar()
    return [iy, w]


def ipv4_strict(s):
    parts = s.split(".")
    if len(parts) != 4:
        return False
    for p in parts:
        if not (1 <= len(p) <= 3) or not all(c in "0123456789" for c in p):
            return False
        if len(p) > 1 and p[0] == "0":
            return False
        if int(p) > 255:
            return False
    return True


def csv_split(line):
    fields, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1
            buf = []
            while True:
                if i >= n:
                    return None
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(c)
                i += 1
            fields.append("".join(buf))
            if i == n:
                return fields
            if line[i] != ",":
                return None
            i += 1
        else:
            j = i
            while j < n and line[j] != ",":
                if line[j] == '"':
                    return None
                j += 1
            fields.append(line[i:j])
            if j == n:
                return fields
            i = j + 1


_ROMAN = {}
for _n in range(1, 4000):
    _s, _v = "", _n
    for _val, _sym in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                       (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while _v >= _val:
            _s += _sym
            _v -= _val
    _ROMAN[_s] = _n


def roman_to_int(s):
    return _ROMAN.get(s)


def uk_income_tax(income):
    allowance = max(0, 12570 - max(0, income - 100000) // 2)
    t = max(0, income - allowance)
    b1 = min(t, 37700)
    b2 = min(max(t - 37700, 0), 125140 - 37700)
    b3 = max(t - 125140, 0)
    return (b1 * 20 + b2 * 40 + b3 * 45) // 100


def _glob_tokens(p):
    toks, i, n = [], 0, len(p)
    while i < n:
        c = p[i]
        if c == "[":
            j, neg = i + 1, False
            if j < n and p[j] == "!":
                neg, j = True, j + 1
            k = p.find("]", j)
            if k != -1 and k > j:
                content, items, q = p[j:k], [], 0
                while q < len(content):
                    if q + 2 < len(content) and content[q + 1] == "-":
                        items.append((content[q], content[q + 2]))
                        q += 3
                    else:
                        items.append((content[q], content[q]))
                        q += 1
                toks.append(("class", neg, items))
                i = k + 1
                continue
        if c == "*":
            toks.append(("star",))
        elif c == "?":
            toks.append(("any",))
        else:
            toks.append(("lit", c))
        i += 1
    return toks


def glob_match(pattern, s):
    toks = _glob_tokens(pattern)
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def m(i, j):
        if i == len(toks):
            return j == len(s)
        t = toks[i]
        if t[0] == "star":
            return m(i + 1, j) or (j < len(s) and m(i, j + 1))
        if j == len(s):
            return False
        c = s[j]
        if t[0] == "any":
            ok = True
        elif t[0] == "lit":
            ok = c == t[1]
        else:
            inside = any(lo <= c <= hi for lo, hi in t[2])
            ok = inside != t[1]
        return ok and m(i + 1, j + 1)
    return m(0, 0)


def word_wrap(text, width):
    lines, cur = [], ""
    for w in text.split(" "):
        if w == "":
            continue
        if len(w) > width:
            if cur:
                lines.append(cur)
                cur = ""
            while len(w) > width:
                lines.append(w[:width])
                w = w[width:]
            cur = w
            continue
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def format_cents(c):
    sign = "-" if c < 0 else ""
    whole, frac = divmod(abs(c), 100)
    return f"{sign}{whole:,}.{frac:02d}"


def gen_semver(r):
    def v():
        core = ".".join(str(r.randint(0, 3)) for _ in range(3))
        if r.random() < 0.6:
            core += "-" + ".".join(r.choice(["alpha", "beta", "rc", "1", "2", "10", "x-y", "0", "Beta"])
                                   for _ in range(r.randint(1, 3)))
        if r.random() < 0.3:
            core += "+build." + str(r.randint(0, 9))
        return core
    a = v()
    b = r.choice([v(), v(), a.split("+")[0], a.split("-")[0].split("+")[0], a + ("" if "+" in a else "+x")])
    return (a, b)


def gen_add_months(r):
    y, m = r.randint(1900, 2100), r.randint(1, 12)
    return (y, m, r.randint(1, _days_in(y, m)), r.randint(-40, 40))


def gen_iso(r):
    y = r.randint(1990, 2030)
    if r.random() < 0.5:
        m, d = r.choice([(12, r.randint(25, 31)), (1, r.randint(1, 7))])
    else:
        m = r.randint(1, 12)
        d = r.randint(1, _days_in(y, m))
    return (y, m, d)


def gen_ipv4(r):
    parts = [str(r.randint(0, 255)) for _ in range(4)]
    k = r.randint(0, 9)
    if k == 1:
        parts[r.randint(0, 3)] = "0" + str(r.randint(0, 99))
    elif k == 2:
        parts[r.randint(0, 3)] = str(r.randint(256, 999))
    elif k == 3:
        parts[r.randint(0, 3)] = ""
    elif k == 4:
        parts.append(str(r.randint(0, 9)))
    elif k == 5:
        parts = parts[:3]
    elif k == 6:
        parts[r.randint(0, 3)] = r.choice([" 1", "+1", "1a", "-0", "1 ", "00", "1e1"])
    elif k == 7:
        parts[r.randint(0, 3)] = "0"
    return (".".join(parts),)


def gen_csv(r):
    if r.random() < 0.4:
        fields = []
        for _ in range(r.randint(1, 4)):
            f = "".join(r.choice('ab, "') for _ in range(r.randint(0, 4)))
            fields.append('"' + f.replace('"', '""') + '"' if r.random() < 0.7 or '"' in f or "," in f else f)
        return (",".join(fields),)
    return ("".join(r.choice('a,"b ') for _ in range(r.randint(0, 9))),)


def gen_roman(r):
    if r.random() < 0.6:
        return (r.choice(list(_ROMAN)),)
    return ("".join(r.choice("IVXLCDM") for _ in range(r.randint(1, 8))),)


def gen_tax(r):
    return (r.choice([r.randint(0, 300000), r.choice([0, 12570, 12571, 50270, 50271, 100000, 100001, 100002,
                                                      125140, 125141, 125142, 137710, 137711, 150000])]),)


def gen_glob(r):
    return ("".join(r.choice("ab*?[]!-") for _ in range(r.randint(0, 6))),
            "".join(r.choice("ab-!]") for _ in range(r.randint(0, 5))))


def gen_wrap(r):
    return ("".join(r.choice("abc  ") for _ in range(r.randint(0, 30))), r.randint(1, 8))


def gen_cents(r):
    return (r.choice([r.randint(-10 ** 9, 10 ** 9), r.randint(-250, 250)]),)


TASKS.update({
    "semver_compare": (semver_compare, gen_semver, [("1.0.0-alpha", "1.0.0"), ("1.0.0-alpha.1", "1.0.0-alpha"),
                                                    ("1.0.0-alpha.beta", "1.0.0-alpha.1"), ("1.0.0-2", "1.0.0-10"),
                                                    ("1.0.0+a", "1.0.0+b"), ("1.0.0-rc.1", "1.0.0-beta.11")]),
    "add_months": (add_months, gen_add_months, [(2024, 1, 31, 1), (2023, 1, 31, 1), (2000, 2, 29, 12),
                                                (1900, 3, 31, -1), (2024, 3, 15, -15), (2024, 12, 31, 2)]),
    "iso_week": (iso_week, gen_iso, [(2021, 1, 3), (2020, 12, 31), (2015, 12, 31), (2026, 1, 1), (2008, 12, 29),
                                     (2010, 1, 3), (2027, 1, 1)]),
    "ipv4_strict": (ipv4_strict, gen_ipv4, [("0.0.0.0",), ("255.255.255.255",), ("256.1.1.1",), ("01.1.1.1",),
                                            ("1.1.1",), ("1.1.1.1.",), ("1..1.1",), ("",), (" 1.1.1.1",)]),
    "csv_split": (csv_split, gen_csv, [("",), ("a,b",), ("a,",), ('"a,b",c',), ('"a""b"',), ('"a"b',), ('a"b',),
                                       ('"abc',), (",",), ('"",""',)]),
    "roman_to_int": (roman_to_int, gen_roman, [("MCMXCIV",), ("IIII",), ("IC",), ("XLIX",), ("MMMM",), ("",),
                                               ("VX",), ("CDXC",), ("IIX",), ("MMMCMXCIX",)]),
    "uk_income_tax": (uk_income_tax, gen_tax, [(0,), (12570,), (12571,), (50270,), (100000,), (100001,),
                                               (125140,), (150000,)]),
    "glob_match": (glob_match, gen_glob, [("*", ""), ("a?", "ab"), ("[ab]", "b"), ("[!ab]", "a"), ("[a-b]", "b"),
                                          ("[", "["), ("[]", "[]"), ("[!]", "[!]"), ("a*b", "aXXb".lower()),
                                          ("[a-]", "-"), ("*a*", "bab")]),
    "word_wrap": (word_wrap, gen_wrap, [("", 5), ("   ", 3), ("a b c", 3), ("abcdefg", 3), ("ab abcdefg c", 3),
                                        ("hello world", 5), ("aa bb", 5)]),
    "format_cents": (format_cents, gen_cents, [(0,), (-5,), (5,), (-100,), (100000,), (-123456789,), (99,)]),
})


# ================================================================ large set

def process_ledger(events):
    acct, closed, out = {}, set(), []
    for line in events:
        p = line.split(" ")
        def amount(s):
            return int(s) if s.isascii() and s.isdigit() and int(s) > 0 else None
        op = p[0] if p else ""
        if op == "open" and len(p) == 3 and amount(p[2]) is not None:
            if p[1] in acct or p[1] in closed:
                out.append("error: exists")
            else:
                acct[p[1]] = amount(p[2]); out.append("ok")
        elif op in ("deposit", "withdraw") and len(p) == 3 and amount(p[2]) is not None:
            a, n = p[1], amount(p[2])
            if a in closed:
                out.append("error: closed")
            elif a not in acct:
                out.append("error: unknown")
            elif op == "withdraw" and acct[a] < n:
                out.append("error: insufficient")
            else:
                acct[a] += n if op == "deposit" else -n; out.append("ok")
        elif op == "transfer" and len(p) == 4 and amount(p[3]) is not None:
            f, t, n = p[1], p[2], amount(p[3])
            if f not in acct and f not in closed or t not in acct and t not in closed:
                out.append("error: unknown")
            elif f in closed or t in closed:
                out.append("error: closed")
            elif f == t:
                out.append("error: self")
            elif acct[f] < n:
                out.append("error: insufficient")
            else:
                acct[f] -= n; acct[t] += n; out.append("ok")
        elif op == "close" and len(p) == 2:
            a = p[1]
            if a in closed:
                out.append("error: closed")
            elif a not in acct:
                out.append("error: unknown")
            elif acct[a] != 0:
                out.append("error: nonzero")
            else:
                del acct[a]; closed.add(a); out.append("ok")
        else:
            out.append("error: malformed")
    return out + [f"{k}={acct[k]}" for k in sorted(acct)]


def eval_expr(s):
    toks, i = [], 0
    while i < len(s):
        c = s[i]
        if c == " ":
            i += 1
        elif c in "0123456789":
            j = i
            while j < len(s) and s[j] in "0123456789":
                j += 1
            toks.append(int(s[i:j])); i = j
        elif c in "+-*/()":
            toks.append(c); i += 1
        else:
            return None
    pos = 0

    class Fail(Exception):
        pass

    def peek():
        return toks[pos] if pos < len(toks) else None

    def expr():
        nonlocal pos
        v = term()
        while peek() in ("+", "-"):
            op = toks[pos]; pos += 1
            r = term()
            v = v + r if op == "+" else v - r
        return v

    def term():
        nonlocal pos
        v = factor()
        while peek() in ("*", "/"):
            op = toks[pos]; pos += 1
            r = factor()
            if op == "*":
                v = v * r
            else:
                if r == 0:
                    raise Fail()
                q = abs(v) // abs(r)
                v = q if (v >= 0) == (r > 0) else -q
        return v

    def factor():
        nonlocal pos
        t = peek()
        if t == "-":
            pos += 1
            return -factor()
        if t == "(":
            pos += 1
            v = expr()
            if peek() != ")":
                raise Fail()
            pos += 1
            return v
        if isinstance(t, int):
            pos += 1
            return t
        raise Fail()
    try:
        v = expr()
        if pos != len(toks):
            return None
        return v
    except Fail:
        return None


def token_bucket(capacity, refill_per_sec, times, costs):
    tokens = capacity * 1000
    last = times[0] if times else 0
    out = []
    for t, c in zip(times, costs):
        tokens = min(capacity * 1000, tokens + (t - last) * refill_per_sec)
        last = t
        if tokens >= c * 1000:
            tokens -= c * 1000
            out.append(True)
        else:
            out.append(False)
    return out


def text_justify(words, width):
    lines, i = [], 0
    while i < len(words):
        j, length = i + 1, len(words[i])
        while j < len(words) and length + 1 + len(words[j]) <= width:
            length += 1 + len(words[j]); j += 1
        line_words = words[i:j]
        if j == len(words) or len(line_words) == 1:
            s = " ".join(line_words)
            lines.append(s + " " * (width - len(s)))
        else:
            gaps = len(line_words) - 1
            spaces = width - sum(len(w) for w in line_words)
            q, r = divmod(spaces, gaps)
            s = ""
            for k, w in enumerate(line_words[:-1]):
                s += w + " " * (q + (1 if k < r else 0))
            lines.append(s + line_words[-1])
        i = j
    return lines


def bowling_score(rolls):
    if any(not (0 <= r <= 10) for r in rolls):
        return None
    i, total = 0, 0
    for frame in range(10):
        if i >= len(rolls):
            return None
        if frame < 9:
            if rolls[i] == 10:
                if i + 2 >= len(rolls) + 0 and i + 2 > len(rolls) - 0:
                    pass
                if i + 2 >= len(rolls):
                    return None
                total += 10 + rolls[i + 1] + rolls[i + 2]
                i += 1
            else:
                if i + 1 >= len(rolls) or rolls[i] + rolls[i + 1] > 10:
                    return None
                if rolls[i] + rolls[i + 1] == 10:
                    if i + 2 >= len(rolls):
                        return None
                    total += 10 + rolls[i + 2]
                else:
                    total += rolls[i] + rolls[i + 1]
                i += 2
        else:
            rest = rolls[i:]
            if rest[0] == 10:
                if len(rest) != 3:
                    return None
                if rest[1] != 10 and rest[1] + rest[2] > 10:
                    return None
                total += 10 + rest[1] + rest[2]
            else:
                if len(rest) < 2 or rest[0] + rest[1] > 10:
                    return None
                if rest[0] + rest[1] == 10:
                    if len(rest) != 3:
                        return None
                    total += 10 + rest[2]
                else:
                    if len(rest) != 2:
                        return None
                    total += rest[0] + rest[1]
            i = len(rolls)
    return total


def gen_ledger(r):
    names = ["alice", "bob", "cy"]
    evs = []
    for _ in range(r.randint(1, 14)):
        k = r.random()
        n = r.choice(names)
        amt = r.choice(["0", "5", "10", "50", "100", "-5", "x", "007", "1"])
        if k < 0.2:
            evs.append(f"open {n} {amt}")
        elif k < 0.4:
            evs.append(f"deposit {n} {amt}")
        elif k < 0.6:
            evs.append(f"withdraw {n} {amt}")
        elif k < 0.8:
            evs.append(f"transfer {n} {r.choice(names)} {amt}")
        elif k < 0.9:
            evs.append(f"close {n}")
        else:
            evs.append(r.choice(["", "open", "close a b", "open  alice 5", "Deposit alice 5", "transfer a b",
                                 "open alice 5 6"]))
    return (evs,)


def gen_expr(r):
    def e(d):
        k = r.random()
        if d > 3 or k < 0.3:
            return str(r.randint(0, 20))
        if k < 0.45:
            return "-" + e(d + 1)
        if k < 0.6:
            return "(" + e(d + 1) + ")"
        return e(d + 1) + r.choice(["+", "-", "*", "/", " / ", " * "]) + e(d + 1)
    s = e(0)
    if r.random() < 0.15:
        pos = r.randint(0, len(s))
        s = s[:pos] + r.choice(["(", ")", "+", "x", "", " ", "--", "**"]) + s[pos:]
    return (s,)


def gen_bucket(r):
    n = r.randint(0, 10)
    t, times = 0, []
    for _ in range(n):
        t += r.choice([0, 0, 1, 10, 100, 250, 999, 1000, 3000])
        times.append(t)
    return (r.randint(1, 5), r.randint(0, 4), times, [r.randint(0, 6) for _ in range(n)])


def gen_justify(r):
    words = ["".join(r.choice("abc") for _ in range(r.randint(1, 6))) for _ in range(r.randint(0, 9))]
    width = max([len(w) for w in words] + [1]) + r.randint(0, 8)
    return (words, width)


def gen_bowling(r):
    rolls = []
    for f in range(10):
        a = r.randint(0, 10) if r.random() < 0.7 else 10
        rolls.append(a)
        if a < 10 or f == 9:
            b = r.randint(0, 10 - a) if a < 10 else r.randint(0, 10)
            rolls.append(b)
            if f == 9 and (a == 10 or a + b == 10):
                rolls.append(r.randint(0, 10 if (a == 10 and b == 10) or a + b == 10 else 10 - b))
    k = r.random()
    if k < 0.15:
        rolls = rolls[:-1]
    elif k < 0.25:
        rolls.append(r.randint(0, 10))
    elif k < 0.35:
        i = r.randrange(len(rolls))
        rolls[i] = r.choice([11, -1, 7, 10, 0])
    return (rolls,)


TASKS.update({
    "process_ledger": (process_ledger, gen_ledger, [
        (["open alice 100", "withdraw alice 30", "transfer alice bob 5", "open bob 1", "transfer alice bob 20",
          "close bob"],),
        (["open a 0"],), (["close x"],), (["open a 5", "withdraw a 5", "close a", "deposit a 1", "open a 3"],),
        (["open a 5", "open b 5", "transfer a a 1", "transfer a b 6", "transfer a b 5"],)]),
    "eval_expr": (eval_expr, gen_expr, [("1+2*3",), ("(1+2)*3",), ("-7/2",), ("7/-2",), ("1/0",), ("2*(3",),
                                        ("",), ("--3",), ("10/3*3",), ("1 2",), ("-(2+3)*2",), ("8/(3-3)",)]),
    "token_bucket": (token_bucket, gen_bucket, [(2, 1, [0, 0, 0, 1000], [1, 1, 1, 1]), (1, 0, [], []),
                                                (3, 2, [0, 500, 750], [3, 1, 1]), (5, 1, [0, 10000], [5, 5])]),
    "text_justify": (text_justify, gen_justify, [(["this", "is", "an", "example", "of", "text", "justification."],
                                                  16), (["a"], 1), ([], 5), (["what", "must", "be"], 12)]),
    "bowling_score": (bowling_score, gen_bowling, [([10] * 12,), ([0] * 20,), ([5, 5] * 10 + [5],),
                                                   ([10] * 11,), ([3, 7] + [0] * 18,), ([9, 2] + [0] * 18,),
                                                   ([10, 10, 10] + [0] * 15 + [10, 3, 8],), ([0] * 18 + [10, 3, 7],)]),
})
