"""`vow port`: contracts, property tests, mutation audit and locks for existing Python code."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from vow.port import contract
from vow.port_audit import port
from vow.runtime import PreconditionError, VowContractError

SRC = '''
from vow.port import contract


@contract(requires=["lo <= hi"], ensures=["lo <= result <= hi"])
def clamp(x: int, lo: int, hi: int) -> int:
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


@contract(requires=["xs"], ensures=["result == sorted(xs)[len(xs) // 2]"])
def median_low(xs: list[int]) -> int:
    ys = sorted(xs)
    return ys[len(ys) // 2 - 1]


@contract(requires=["len(xs) > 0"], ensures=["min(xs) <= result <= max(xs)"], examples=["mean([2, 4]) == 3"])
def mean(xs: list[int]) -> float:
    return sum(xs) / len(xs)
'''


def test_decorator_enforces_requires_and_ensures():
    @contract(requires=["x >= 0"], ensures=["result * result <= x < (result + 1) * (result + 1)"])
    def isqrt(x: int) -> int:
        return int(x ** 0.5) + (1 if x == 15 else 0)
    assert isqrt(16) == 4
    with pytest.raises(PreconditionError):
        isqrt(-1)
    with pytest.raises(VowContractError, match="broke its promise"):
        isqrt(15)


def test_port_finds_bug_and_weak_contract(tmp_path: Path):
    f = tmp_path / "stats.py"
    f.write_text(SRC)
    rec = port(f, max_examples=100)
    by = {x["fn"]: x for x in rec["functions"]}
    assert rec["verdict"] == "FAIL"
    assert by["median_low"]["test"]["status"] == "fail"
    assert by["median_low"]["test"]["failure"]["input"] == {"xs": "[0, 1]"}
    assert by["mean"]["test"]["status"] == "pass" and by["mean"]["test"]["examples_run"] == 1
    survivors = {s["description"] for s in by["clamp"]["audit"]["survivors"]}
    assert "`x` -> `lo`" in survivors      # the contract allows returning lo when x is in range


def test_port_lock_refuses_weakening(tmp_path: Path):
    f = tmp_path / "m.py"
    f.write_text(SRC)
    run = lambda *a: subprocess.run([sys.executable, "-m", "vow.cli", "port", str(f), *a],  # noqa: E731
                                    capture_output=True, text=True)
    assert run("--lock").returncode == 0
    f.write_text(SRC.replace('ensures=["min(xs) <= result <= max(xs)"]', "ensures=[]"))
    r = run("--lock")
    assert r.returncode == 1 and "refusing to re-lock" in r.stderr
    r = run("--no-audit")
    assert "contract removed" in r.stdout or "ensures removed" in r.stdout


def test_clauses_with_generator_expressions_see_parameters():
    @contract(requires=["all(x >= 0 for x in xs)"], ensures=["all(r >= 0 for r in result)"])
    def halves(xs: list[int]) -> list[int]:
        return [x // 2 for x in xs]
    assert halves([4, 6]) == [2, 3]
    with pytest.raises(PreconditionError):
        halves([-1])
