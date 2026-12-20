import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import word_wrap


def reference(text, width):
    # Independent char-by-char simulation of the spec.
    words = []
    cur_word = ""
    for ch in text:
        if ch.isalpha():
            cur_word += ch
        else:
            if cur_word:
                words.append(cur_word)
            cur_word = ""
    if cur_word:
        words.append(cur_word)
    out = []
    line = ""
    for w in words:
        if len(w) > width:
            if line:
                out.append(line)
                line = ""
            rest = w
            while len(rest) > width:
                out.append(rest[:width])
                rest = rest[width:]
            line = rest
        elif line == "":
            line = w
        elif len(line) + 1 + len(w) <= width:
            line = line + " " + w
        else:
            out.append(line)
            line = w
    if line:
        out.append(line)
    return out


def test_examples():
    assert word_wrap("hello world", 5) == ["hello", "world"]
    assert word_wrap("a b c", 3) == ["a b", "c"]
    assert word_wrap("ab abcdefg c", 3) == ["ab", "abc", "def", "g c"]


def test_edge_cases():
    assert word_wrap("", 1) == []
    assert word_wrap("   ", 4) == []
    assert word_wrap("  hi   there  ", 20) == ["hi there"]
    assert word_wrap("abcdef", 3) == ["abc", "def"]
    assert word_wrap("abcdef x", 3) == ["abc", "def", "x"]
    assert word_wrap("a", 1) == ["a"]
    assert word_wrap("abc", 1) == ["a", "b", "c"]
    assert word_wrap("ab cd", 2) == ["ab", "cd"]


def test_random_against_reference():
    rng = random.Random(1234)
    alphabet = "abcxyz    "
    for _ in range(20000):
        n = rng.randint(0, 40)
        text = "".join(rng.choice(alphabet) for _ in range(n))
        width = rng.randint(1, 12)
        assert word_wrap(text, width) == reference(text, width), (text, width)
        for line in word_wrap(text, width):
            assert 1 <= len(line) <= width


if __name__ == "__main__":
    test_examples()
    test_edge_cases()
    test_random_against_reference()
    print("all tests passed")
