import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import roman_to_int

def canon(n):
    vals = [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    out = ""
    for v, sym in vals:
        while n >= v:
            out += sym; n -= v
    return out

def test_all():
    for n in range(1, 4000):
        assert roman_to_int(canon(n)) == n, n
    assert roman_to_int("MCMXCIV") == 1994
    assert roman_to_int("XLIX") == 49
    for bad in ["IIII", "IC", "VX", "MMMM", "", "iv", "IIV", "VV", "LL", "XXXX", "CMM", "MCMC", "IL", "XM", "DM", "VL", " I", "I ", "MMMCMXCIX"[:0] + "MMMM"]:
        assert roman_to_int(bad) is None, bad
    assert roman_to_int("MMMCMXCIX") == 3999
    print("ok")

if __name__ == "__main__":
    test_all()
