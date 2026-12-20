"""Check that every example gives the verdict the README documents. Run: python scripts/check_examples.py"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {
    "accumulate.vow": "PASS",
    "bank.vow": "PASS",
    "binary_search.vow": "WARN",
    "buggy_average.vow": "FAIL",
    "weak_contract.vow": "WARN",
}


def main() -> int:
    bad = 0
    for name, want in EXPECTED.items():
        p = subprocess.run([sys.executable, "-m", "vow.cli", "verify", str(ROOT / "examples" / name)],
                           capture_output=True, text=True, timeout=300)
        line = next((l for l in p.stdout.splitlines() if l.startswith("VERDICT:")), "VERDICT: none")
        got = line.split()[1]
        ok = got == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {got} (expected {want})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
