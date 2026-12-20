import csv, io, itertools, random, sys
sys.path.insert(0, ".")
from solution import csv_split

cases = {
    "a,b": ["a", "b"],
    '"a,b",c': ["a,b", "c"],
    '"a""b"': ['a"b'],
    "a,": ["a", ""],
    "": [""],
    ",": ["", ""],
    '""': [""],
    '"""': None,
    '"""a"""': ['"a"'],
    '"a"b': None,
    'a"b': None,
    '"a': None,
    'a,"b': None,
    '"a",': ["a", ""],
    '"a" ,b': None,
    ",,": ["", "", ""],
}
for k, v in cases.items():
    got = csv_split(k)
    assert got == v, (k, got, v)

# Randomized check on well-formed rows against Python's csv module.
rng = random.Random(1)
alphabet = 'ab ,"\n'[:-1]
for _ in range(20000):
    fields = ["".join(rng.choice('ab,"x ') for _ in range(rng.randint(0, 5))) for _ in range(rng.randint(1, 4))]
    buf = io.StringIO()
    csv.writer(buf, lineterminator="").writerow(fields)
    line = buf.getvalue()
    if "\n" in line or "\r" in line:
        continue
    assert csv_split(line) == fields, (line, csv_split(line), fields)

# Totality: never raises on arbitrary short strings.
for L in range(0, 6):
    for t in itertools.product('a,"', repeat=L):
        csv_split("".join(t))
print("all tests passed")
