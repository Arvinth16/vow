import re, random, sys
sys.path.insert(0, ".")
from solution import ipv4_strict as f

assert f("0.0.0.0") is True
assert f("255.255.255.255") is True
assert f("01.1.1.1") is False
assert f("256.1.1.1") is False
assert f("1.1.1") is False
assert f("1.1.1.1\n") is False
assert f(" 1.1.1.1") is False
assert f("+1.1.1.1") is False
assert f("1..1.1") is False
assert f("1.1.1.1.") is False
assert f("1.1.1.") is False
assert f("") is False
assert f("0.00.0.0") is False
assert f("1.1.1.1234") is False
assert f("١.1.1.1") is False  # non-ASCII digit
assert f("1.1.1.-1") is False
assert f("1.1.1.a") is False
assert f("255.255.255.2550") is False
assert f("00.0.0.0") is False
assert f("249.199.9.0") is True

def ref(s):
    return re.fullmatch(r"(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})", s, re.ASCII) is not None and all(int(p) <= 255 for p in s.split("."))

alphabet = "0123456789.."
random.seed(1)
for _ in range(200000):
    n = random.randint(0, 16)
    s = "".join(random.choice(alphabet) for _ in range(n))
    assert f(s) == ref(s), repr(s)
for a in range(256):
    for b in (0, 9, 10, 99, 100, 255):
        s = f"{a}.{b}.0.255"
        assert f(s) == ref(s) == True, s
print("all tests passed")
