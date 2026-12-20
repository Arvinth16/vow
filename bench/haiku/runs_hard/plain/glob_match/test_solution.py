import itertools
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import glob_match, _parse  # noqa: E402


CASES = [
    ("a*b", "axxb", True),
    ("[!ab]", "a", False),
    ("[!ab]", "c", True),
    ("[a-]", "-", True),
    ("[a-]", "a", True),
    ("[a-]", "b", False),
    ("[", "[", True),
    ("[]", "[]", True),
    ("[]", "]", False),
    ("[!]", "[!]", True),
    ("[!]", "!", False),
    ("?", "x", True),
    ("?", "", False),
    ("", "", True),
    ("", "a", False),
    ("*", "", True),
    ("*", "anything", True),
    ("a*", "a", True),
    ("*a", "ba", True),
    ("*a", "ab", False),
    ("a*b*c", "aXbYc", True),
    ("a*b*c", "aXbYd", False),
    ("[a-c]", "b", True),
    ("[a-c]", "d", False),
    ("[c-a]", "b", False),      # reversed range is empty
    ("[-a]", "-", True),
    ("[a-z]x", "mx", True),
    ("[ab", "[ab", True),        # no closing ']' -> ordinary '['
    ("[ab", "a", False),
    ("a[]b", "a[]b", True),
    ("a[]]", "a[]]", True),      # empty class -> '[' literal, then ']' ']'
    ("a[]]", "a]]", False),
    ("[!!]", "x", True),
    ("[!!]", "!", False),
    ("*?*", "", False),
    ("*?*", "z", True),
    ("**a", "xxa", True),
    ("\u00e9?", "\u00e9x", True),
    ("[\u00e0-\u00ff]", "\u00e9", True),
    ("a-b", "a-b", True),
    ("[a-c-e]", "-", True),      # 'c-e' is not a range here: '-' is a char
    ("[a-c-e]", "d", False),
]


def _reference(pattern, s):
    """Independent brute-force matcher over the same token list."""
    toks = _parse(pattern)

    def ok(t, c):
        if t[0] == "any":
            return True
        if t[0] == "lit":
            return c == t[1]
        inside = any(lo <= ord(c) <= hi for lo, hi in t[2])
        return inside != t[1]

    def rec(p, k):
        if p == len(toks):
            return k == len(s)
        if toks[p][0] == "star":
            return any(rec(p + 1, kk) for kk in range(k, len(s) + 1))
        return k < len(s) and ok(toks[p], s[k]) and rec(p + 1, k + 1)

    return rec(0, 0)


def run():
    failures = 0
    for pat, s, want in CASES:
        got = glob_match(pat, s)
        if got != want:
            failures += 1
            print("FAIL", repr(pat), repr(s), "want", want, "got", got)

    rng = random.Random(1234)
    alphabet_pat = ["a", "b", "*", "?", "[", "]", "!", "-", "[!a-b]", "[ab]", "c"]
    alphabet_s = ["a", "b", "c", "-", "[", "]", "!", "*", "?"]
    for _ in range(20000):
        pat = "".join(rng.choice(alphabet_pat) for _ in range(rng.randint(0, 7)))
        s = "".join(rng.choice(alphabet_s) for _ in range(rng.randint(0, 7)))
        if glob_match(pat, s) != _reference(pat, s):
            failures += 1
            print("MISMATCH", repr(pat), repr(s))
            if failures > 20:
                break

    print("failures:", failures)
    return failures


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
