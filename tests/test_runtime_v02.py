"""0.2 runtime and prover behaviour: one Python frame per Vow call, deterministic solver budgets,
Vow-style values in reports, and modules built by 0.1.x still loading."""
from __future__ import annotations

import sys

import pytest
import z3

from vow import runtime as rt
from vow.pipeline import compile_source, load_module
from vow.proptest import vshow
from vow.symvals import make_solver

COUNT_DOWN = """fn count_down(n: Int) -> Int
  requires n >= 0
  ensures result == 0
  decreases n
{
  if n == 0 { 0 } else { count_down(n - 1) }
}
"""


def test_each_vow_call_uses_one_python_frame():
    m = load_module(compile_source(COUNT_DOWN).python)
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(1000)
    try:
        assert m.count_down(950) == 0     # two frames per call ran out near 495
    finally:
        sys.setrecursionlimit(old)


def test_inline_contract_still_checks_requires_ensures_and_measure():
    src = ("fn bad(n: Int) -> Int\n  requires n >= 0\n  ensures result > n\n{\n  n\n}\n\n"
           "fn loops(n: Int) -> Int\n  requires n >= 0\n  ensures true\n  decreases n\n{\n"
           "  if n == 0 { 0 } else { loops(n) }\n}\n")
    m = load_module(compile_source(src).python)
    with pytest.raises(rt.PreconditionError):
        m.bad(-1)
    with pytest.raises(rt.VowContractError, match="broke its promise"):
        m.bad(3)
    with pytest.raises(rt.VowContractError, match="did not decrease"):
        m.loops(2)
    assert rt._depth == 0 and all(not s for s in rt._measures.values())


def test_decorator_from_older_builds_still_works():
    @rt.contract("inc", pre=[(lambda x: x >= 0, "inc:requires1", "x >= 0")],
                 post=[(lambda x, r: r == x + 1, "inc#1", "result == x + 1")])
    def inc(x):
        return x + 1
    assert inc(2) == 3
    with pytest.raises(rt.PreconditionError):
        inc(-1)


def test_solver_budget_is_counted_in_steps_not_seconds():
    x, y = z3.Ints("x y")
    results = []
    for _ in range(3):
        s = make_solver(250)
        s.add(x * x * x + y * y * y == 1000000007 * x * y + 3, x > 1, y > 1)
        results.append((str(s.check()), s.reason_unknown()))
    assert results == [("unknown", "canceled")] * 3


def test_values_are_reported_the_way_vow_writes_them():
    assert vshow((1, 2)) == "[1, 2]"
    assert vshow(True) == "true"
    assert vshow('a"b') == '"a\\"b"'
    assert "with {a: [1], b: false}" in str(rt.VowContractError("k", "f#1", "m", {"a": (1,), "b": False}))
