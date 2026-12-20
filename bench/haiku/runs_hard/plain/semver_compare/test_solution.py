import random
from functools import cmp_to_key
from solution import semver_compare

def test_examples():
    assert semver_compare("1.0.0-alpha", "1.0.0") == -1
    assert semver_compare("1.0.0-2", "1.0.0-10") == -1
    assert semver_compare("1.0.0-alpha.beta", "1.0.0-alpha.1") == 1
    assert semver_compare("1.0.0+a", "1.0.0+b") == 0

def test_spec_order():
    order = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta",
             "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0"]
    for i in range(len(order)):
        for j in range(len(order)):
            exp = (i > j) - (i < j)
            assert semver_compare(order[i], order[j]) == exp, (order[i], order[j])

def test_core_and_build_and_hyphens():
    assert semver_compare("1.9.0", "1.10.0") == -1
    assert semver_compare("2.0.0", "1.99.99") == 1
    assert semver_compare("1.0.0-a-b", "1.0.0-a") == 1
    assert semver_compare("1.0.0+build-1", "1.0.0") == 0
    assert semver_compare("1.0.0-x+z-9", "1.0.0-x+a") == 0
    assert semver_compare("1.0.0-9", "1.0.0-a") == -1
    assert semver_compare("1.0.0-a.9", "1.0.0-a.10") == -1

def test_antisymmetry_random():
    alpha = "ab-Z9"
    def rnd_ident():
        return "".join(random.choice(alpha) for _ in range(random.randint(1, 3)))
    def rnd():
        s = f"{random.randint(0,3)}.{random.randint(0,3)}.{random.randint(0,3)}"
        if random.random() < 0.7:
            s += "-" + ".".join(rnd_ident() for _ in range(random.randint(1, 3)))
        if random.random() < 0.3:
            s += "+" + rnd_ident()
        return s
    for _ in range(3000):
        x, y = rnd(), rnd()
        assert semver_compare(x, y) == -semver_compare(y, x)
        assert semver_compare(x, x) == 0
