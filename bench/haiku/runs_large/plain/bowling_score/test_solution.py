import itertools, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import bowling_score as f

assert f([10] * 12) == 300
assert f([5, 5] * 10 + [5]) == 150
assert f([0] * 18 + [10, 3, 7]) == 20
assert f([10] * 11) is None
assert f([]) is None
assert f([0] * 19) is None
assert f([0] * 20) == 0
assert f([0] * 21) is None
assert f([11] + [0] * 19) is None
assert f([-1] + [0] * 19) is None
assert f([0] * 18 + [10, 10, 10]) == 30
assert f([0] * 18 + [10, 5, 5]) == 20
assert f([0] * 18 + [10, 6, 5]) is None  # bonus pair after non-strike sums > 10
assert f([0] * 18 + [5, 5, 10]) == 20
assert f([0] * 18 + [5, 5]) is None
assert f([0] * 18 + [5, 4, 1]) is None  # 3 rolls with no spare
assert f([0] * 18 + [5, 4]) == 9
assert f([0] * 18 + [5, 4, 3]) is None
assert f([10] * 9 + [10, 10, 10]) == 300
assert f([10] * 9 + [0, 0]) == 240

# Reference implementation (brute recursive grammar) for random cross-check.
def ref(rolls):
    if any((not isinstance(r, int)) or r < 0 or r > 10 for r in rolls):
        return None
    def frames(i, k):
        if k == 10:
            return [] if i == len(rolls) else None
        if k == 9:
            return tail(i)
        if i >= len(rolls):
            return None
        if rolls[i] == 10:
            rest = frames(i + 1, k + 1)
            return None if rest is None else [("s", i)] + rest
        if i + 1 >= len(rolls) or rolls[i] + rolls[i + 1] > 10:
            return None
        rest = frames(i + 2, k + 1)
        if rest is None:
            return None
        return [("o", i)] + rest
    def tail(i):
        if i >= len(rolls):
            return None
        a = rolls[i]
        if a == 10:
            if i + 2 >= len(rolls):
                return None
            b1, b2 = rolls[i + 1], rolls[i + 2]
            if b1 != 10 and b1 + b2 > 10:
                return None
            return [("t",)] if i + 3 == len(rolls) else None
        if i + 1 >= len(rolls):
            return None
        b = rolls[i + 1]
        if a + b > 10:
            return None
        if a + b == 10:
            return [("t",)] if i + 3 == len(rolls) else None
        return [("t",)] if i + 2 == len(rolls) else None
    def score(i=0):
        s = 0
        for _ in range(9):
            if rolls[i] == 10:
                s += 10 + rolls[i + 1] + rolls[i + 2]; i += 1
            elif rolls[i] + rolls[i + 1] == 10:
                s += 10 + rolls[i + 2]; i += 2
            else:
                s += rolls[i] + rolls[i + 1]; i += 2
        return s + sum(rolls[i:])
    if frames(0, 0) is None:
        return None
    return score()

random.seed(1)
for _ in range(200000):
    L = random.choice([random.randint(0, 22), random.randint(18, 22)])
    rolls = [random.choice([0, 1, 3, 5, 7, 10, random.randint(0, 10)]) for _ in range(L)]
    assert f(rolls) == ref(rolls), rolls
# Valid random games must score.
def random_game():
    rolls = []
    for fr in range(9):
        p = random.randint(0, 10)
        if p == 10: rolls.append(10)
        else:
            a = random.randint(0, 9); b = random.randint(0, 10 - a)
            rolls += [a, b]
    a = random.randint(0, 10)
    rolls.append(a)
    if a == 10:
        b = random.randint(0, 10); rolls.append(b)
        rolls.append(random.randint(0, 10) if b == 10 else random.randint(0, 10 - b))
    else:
        b = random.randint(0, 10 - a); rolls.append(b)
        if a + b == 10: rolls.append(random.randint(0, 10))
    return rolls
for _ in range(20000):
    g = random_game()
    assert f(g) is not None and f(g) == ref(g), g
    assert f(g + [0]) is None
print("all tests passed")
