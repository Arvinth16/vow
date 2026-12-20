import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import text_justify


def test_example():
    assert text_justify(["this", "is", "an", "example", "of", "text", "justification."], 16) == [
        "this    is    an",
        "example  of text",
        "justification.  ",
    ]


def test_empty():
    assert text_justify([], 5) == []


def test_single_word_fits_exactly():
    assert text_justify(["abcde"], 5) == ["abcde"]


def test_single_word_line_left_justified():
    assert text_justify(["abcde", "x"], 5) == ["abcde", "x    "]


def test_last_line_left_justified():
    assert text_justify(["a", "b", "c"], 5) == ["a b c"]


def test_uneven_gaps_left_bias():
    # 3 words "a","b","c" width 6: spaces 4 over 2 gaps -> 2 each
    assert text_justify(["a", "b", "c", "d"], 5) == ["a b c", "d    "]
    assert text_justify(["a", "bb", "c", "d"], 7) == ["a  bb c", "d      "]


def test_random_properties():
    rnd = random.Random(1)
    for _ in range(3000):
        width = rnd.randint(1, 20)
        n = rnd.randint(0, 15)
        words = ["x" * rnd.randint(1, width) for _ in range(n)]
        res = text_justify(words, width)
        assert all(len(l) == width for l in res)
        # Reconstruct words in order
        joined = []
        for l in res:
            joined.extend(l.split())
        assert joined == words
        # Greedy check: each non-last line plus next word must not fit
        idx = 0
        for li, l in enumerate(res):
            ws = l.split()
            idx += len(ws)
            if li < len(res) - 1:
                nxt = words[idx]
                assert len(" ".join(ws)) + 1 + len(nxt) > width
                if len(ws) >= 2:
                    import re
                    spaces = [len(m) for m in re.findall(r" +", l)]
                    assert max(spaces) - min(spaces) <= 1
                    # left gaps >= right gaps
                    assert spaces == sorted(spaces, reverse=True)
            else:
                s = " ".join(ws)
                assert l == s + " " * (width - len(s))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
