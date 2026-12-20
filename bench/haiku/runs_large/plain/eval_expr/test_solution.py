import random
import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import eval_expr  # noqa: E402


class _Ref:
    """Independent recursive-descent reference for differential testing."""

    class Fail(Exception):
        pass

    def __init__(self, s):
        self.toks = []
        i = 0
        while i < len(s):
            c = s[i]
            if c == " ":
                i += 1
            elif c in "0123456789":
                j = i
                while j < len(s) and s[j] in "0123456789":
                    j += 1
                self.toks.append(("n", int(s[i:j])))
                i = j
            elif c in "+-*/()":
                self.toks.append((c, None))
                i += 1
            else:
                raise _Ref.Fail()
        self.p = 0

    def peek(self):
        return self.toks[self.p][0] if self.p < len(self.toks) else None

    def expr(self):
        v = self.term()
        while self.peek() in ("+", "-"):
            op = self.peek()
            self.p += 1
            r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def term(self):
        v = self.factor()
        while self.peek() in ("*", "/"):
            op = self.peek()
            self.p += 1
            r = self.factor()
            if op == "*":
                v = v * r
            else:
                if r == 0:
                    raise _Ref.Fail()
                q = abs(v) // abs(r)
                v = q if (v < 0) == (r < 0) else -q
        return v

    def factor(self):
        t = self.peek()
        if t == "-":
            self.p += 1
            return -self.factor()
        if t == "(":
            self.p += 1
            v = self.expr()
            if self.peek() != ")":
                raise _Ref.Fail()
            self.p += 1
            return v
        if t == "n":
            v = self.toks[self.p][1]
            self.p += 1
            return v
        raise _Ref.Fail()


def ref_eval(s):
    try:
        r = _Ref(s)
        v = r.expr()
        if r.p != len(r.toks):
            return None
        return v
    except _Ref.Fail:
        return None
    except RecursionError:
        return None


class SpecExamples(unittest.TestCase):
    def test_examples(self):
        cases = {
            "1+2*3": 7,
            "(1+2)*3": 9,
            "-7/2": -3,
            "10/3*3": 9,
            "--3": 3,
            "2*(3": None,
            "1/0": None,
            "7/-2": -3,
            "-7/2": -3,
            "1 2": None,
            "": None,
            "   ": None,
            "+1": None,
            "1+": None,
            "()": None,
            "(1)(2)": None,
            "1-2-3": -4,
            "8/2/2": 2,
            "2-(-3)": 5,
            "-(2)*3": -6,
            "1 + 2": 3,
            "1\t+2": None,
            "1.5": None,
            "٣": None,
            "0": 0,
            "-0": 0,
            "007": 7,
            "1/(2-2)": None,
            "5/0*0": None,
            ")1(": None,
            "(": None,
            ")": None,
            "1+*2": None,
            "-": None,
        }
        for s, want in cases.items():
            with self.subTest(s=s):
                self.assertEqual(eval_expr(s), want)

    def test_big_integers(self):
        big = "9" * 5000
        v = 10 ** 5000 - 1  # value of "9" * 5000, computed without str->int
        self.assertEqual(eval_expr(big), v)
        self.assertEqual(eval_expr(big + "-" + big), 0)
        self.assertEqual(eval_expr(big + "*" + big), v * v)
        self.assertEqual(eval_expr("-" + big + "/1000"), -(v // 1000))

    def test_deep_nesting_and_unary(self):
        self.assertEqual(eval_expr("(" * 5000 + "3" + ")" * 5000), 3)
        self.assertEqual(eval_expr("-" * 10001 + "3"), -3)
        self.assertEqual(eval_expr("-" * 10000 + "3"), 3)


class Differential(unittest.TestCase):
    def test_random(self):
        rng = random.Random(12345)
        alphabet = ["0", "1", "2", "7", "9", "+", "-", "*", "/", "(", ")", " "]
        for _ in range(20000):
            n = rng.randint(0, 12)
            s = "".join(rng.choice(alphabet) for _ in range(n))
            self.assertEqual(eval_expr(s), ref_eval(s), msg=repr(s))

    def test_random_valid_shaped(self):
        rng = random.Random(999)

        def gen(d):
            r = rng.random()
            if d > 3 or r < 0.3:
                return str(rng.randint(0, 20))
            if r < 0.4:
                return "-" + gen(d + 1)
            if r < 0.5:
                return "(" + gen(d + 1) + ")"
            op = rng.choice("+-*/")
            return gen(d + 1) + op + gen(d + 1)

        for _ in range(5000):
            s = gen(0)
            if rng.random() < 0.2 and s:
                k = rng.randrange(len(s))
                s = s[:k] + rng.choice("()+-*/ 1") + s[k:]
            self.assertEqual(eval_expr(s), ref_eval(s), msg=repr(s))


if __name__ == "__main__":
    unittest.main()
