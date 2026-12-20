from solution import format_cents
import random

assert format_cents(0) == "0.00"
assert format_cents(-5) == "-0.05"
assert format_cents(100000) == "1,000.00"
assert format_cents(-123456789) == "-1,234,567.89"
assert format_cents(99) == "0.99"
assert format_cents(-100) == "-1.00"
assert format_cents(1000) == "10.00"
assert format_cents(100000000) == "1,000,000.00"

def ref(c):
    s = str(abs(c)).rjust(3, "0")
    whole, frac = s[:-2], s[-2:]
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:]); whole = whole[:-3]
    groups.insert(0, whole)
    return ("-" if c < 0 else "") + ",".join(groups) + "." + frac

for _ in range(10000):
    c = random.randint(-10**15, 10**15)
    assert format_cents(c) == ref(c), c
for c in range(-5000, 5000):
    assert format_cents(c) == ref(c), c
print("all tests passed")
