"""End-to-end tests of the Vow toolchain."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from vow.audit import audit_all
from vow.lock import compare, write_lock
from vow.parser import parse
from vow.pipeline import compile_source, load_module
from vow.proptest import test_all as property_tests
from vow.prover import prove
from vow.verify import verify

ROOT = Path(__file__).resolve().parent.parent


def codes(src: str) -> list[str]:
    return [d.code for d in compile_source(src).diags]


def run(src: str, fn: str, *args):
    c = compile_source(src)
    assert c.ok, [d.human() for d in c.diags]
    return getattr(load_module(c.python), fn)(*args)


# ---------------------------------------------------------------- front end

@pytest.mark.parametrize("src,fix", [
    ("fn f(x: Int) -> Bool { x > 0 and x < 9 }", "&&"),
    ("fn f(x: Int) -> Int { if x > 0 { 1 } elif x < 0 { 2 } else { 0 } }", "else if"),
    ("fn f(x: Int) { x }", "-> Unit"),
    ("fn f(xs: List<Int>) -> Int { 0 }", "square brackets"),
    ("fn f(x: Int) -> Bool { 0 < x < 9 }", "&&"),
])
def test_foreign_syntax_is_rejected_with_a_fix(src, fix):
    c = compile_source(src)
    assert c.diags and c.diags[0].code == "V001"
    assert fix in (c.diags[0].fix + c.diags[0].message)


def test_non_exhaustive_match_names_the_missing_case():
    src = """
enum Light { Red, Amber, Green }
fn next(l: Light) -> Light
  ensures true
{
  match l { Light.Red => Light.Green, Light.Green => Light.Amber }
}"""
    c = compile_source(src)
    v005 = [d for d in c.diags if d.code == "V005"]
    assert v005 and v005[0].context["missing_case"] == "Light.Amber"


def test_effects_must_be_declared():
    assert "V006" in codes('fn f() -> Unit { print("hi") }')
    assert "V006" not in codes('fn f() -> Unit effects [io] { print("hi") }')


def test_while_needs_a_measure_and_let_is_immutable():
    assert "V009" in codes("fn f(n: Int) -> Int ensures result == 0 { var i = n\n while i > 0 { i -= 1 }\n i }")
    assert "V008" in codes("fn f() -> Int ensures result == 1 { let x = 0\n x = 1\n x }")


def test_recursion_needs_decreases():
    assert "V009" in codes("fn f(n: Int) -> Int ensures result >= 0 { if n <= 0 { 0 } else { f(n - 1) } }")
    assert "V009" not in codes("fn f(n: Int) -> Int decreases n ensures result >= 0 "
                               "{ if n <= 0 { 0 } else { f(n - 1) } }")


def test_trivial_and_missing_contracts_warn():
    assert "V016" in codes("fn f(x: Int) -> Int ensures true { x }")
    assert "V007" in codes("fn f(x: Int) -> Int { x }")


def test_hole_reports_type_and_scope():
    c = compile_source("fn f(x: Int, s: Str) -> Bool ensures result == (x > 0) { hole }")
    h = [d for d in c.diags if d.code == "V010"]
    assert h and h[0].context["expected"] == "Bool" and "x" in h[0].context["in_scope"]


# ---------------------------------------------------------------- run time

def test_euclidean_division_and_bounds_checks():
    src = "fn d(a: Int, b: Int) -> Int requires b != 0 ensures true { a / b }\n" \
          "fn m(a: Int, b: Int) -> Int requires b != 0 ensures result >= 0 { a % b }\n" \
          "fn at(xs: List[Int], i: Int) -> Int ensures true { xs[i] }"
    c = compile_source(src)
    mod = load_module(c.python)
    assert mod.d(-7, 2) == -4 and mod.m(-7, 2) == 1 and mod.m(7, -2) == 1
    with pytest.raises(AssertionError, match="index out of bounds"):
        mod.at((1, 2), 2)
    with pytest.raises(AssertionError, match="index out of bounds"):
        mod.at((1, 2), -1)  # no Python-style negative indexing


def test_refinements_hold_even_when_called_from_python():
    src = "type Cents = Int where self >= 0\nstruct Acct { balance: Cents }\n" \
          "fn mk(n: Int) -> Acct ensures result.balance == n { Acct { balance: n } }"
    mod = load_module(compile_source(src).python)
    assert mod.mk(5).balance == 5
    with pytest.raises(AssertionError, match="Cents"):
        mod.mk(-1)
    with pytest.raises(AssertionError):
        mod.Acct(balance=-3)


def test_option_result_and_try():
    src = """
fn half(x: Int) -> Result[Int, Str]
  ensures match result { Ok(h) => h * 2 == x, Err(_) => x % 2 != 0 }
{
  if x % 2 == 0 { Ok(x / 2) } else { Err("odd") }
}
fn quarter(x: Int) -> Result[Int, Str]
  ensures true
{
  let h = half(x)?
  half(h)
}"""
    mod = load_module(compile_source(src).python)
    assert mod.quarter(8) == mod.Ok(2)
    assert mod.quarter(6) == mod.Err("odd")


# ---------------------------------------------------------------- property tests, prover, audit

BUGGY = """
fn average(xs: List[Int]) -> Int
  ensures result * len(xs) <= sum(xs)
{
  sum(xs) / len(xs)
}"""


def test_property_tests_find_and_shrink_a_bug():
    c = compile_source(BUGGY)
    rep = property_tests(c.result, load_module(c.python))[0]
    assert rep.status == "fail"
    assert rep.failure["kind"] == "div" and rep.failure["input"] == {"xs": "()"}


def test_prover_refutes_with_counterexample_and_proves_binary_search():
    c = compile_source(BUGGY)
    obs = prove(c.result)[0].obligations
    div = next(o for o in obs if o.kind == "div")
    assert div.status == "refuted" and div.cex == {"xs": ()}
    c2 = compile_source((ROOT / "examples" / "binary_search.vow").read_text())
    proof = prove(c2.result)[0]
    assert all(o.status == "proved" for o in proof.obligations), [o.to_dict() for o in proof.obligations]


def test_audit_finds_a_weak_contract():
    weak = """
fn clamp(x: Int, lo: Int, hi: Int) -> Int
  requires lo <= hi
  ensures lo <= result && result <= hi
{
  if x < lo { lo } else if x > hi { hi } else { x }
}"""
    rep = audit_all(parse(weak))[0]
    assert any("`x` ->" in m["description"] for m in rep.to_dict()["survivors"])
    strong = weak.replace("ensures lo <= result && result <= hi",
                          "ensures result == max(lo, min(x, hi))")
    assert audit_all(parse(strong))[0].to_dict()["survivors"] == [] or \
        audit_all(parse(strong))[0].score > rep.score


def test_lock_detects_weakened_ensures(tmp_path):
    f = tmp_path / "abs.vow"
    f.write_text("fn myabs(x: Int) -> Int ensures result >= 0 && (result == x || result == -x) "
                 "{ if x < 0 { -x } else { x } }")
    write_lock(f, parse(f.read_text(), str(f)))
    f.write_text("fn myabs(x: Int) -> Int ensures result >= 0 { if x < 0 { -x } else { x } }")
    c = compile_source(f.read_text(), str(f))
    kinds = [ch.kind for ch in compare(f, c.result).changes]
    assert "weakened-ensures" in kinds
    assert verify(f, max_examples=30, do_audit=False).verdict == "FAIL"


def test_examples_verify():
    for name in ["binary_search.vow", "bank.vow"]:
        rec = verify(ROOT / "examples" / name, max_examples=50)
        assert rec.verdict in ("PASS", "WARN"), json.dumps(rec.to_dict(), default=str)[:2000]


# ---------------------------------------------------------------- regressions found by the benchmark

def test_python_lists_reach_contracts_as_tuples():
    src = """
fn bump(xs: List[Int]) -> List[Int]
  ensures len(result) == len(xs)
  ensures (len(xs) > 0) ==> result == set(xs, 0, xs[0] + 1)
{
  if len(xs) == 0 { xs } else { set(xs, 0, xs[0] + 1) }
}"""
    mod = load_module(compile_source(src).python)
    assert mod.bump([1, 2]) == (2, 2)          # a Python list argument must not break the ensures


def test_standalone_build_runs_without_vow_installed(tmp_path):
    import subprocess, sys
    from vow.codegen_py import generate
    c = compile_source("fn f(x: Int) -> Int ensures result == x + 1 { x + 1 }\nfn main() -> Unit effects [io] "
                       "{ print(to_str(f(41))) }")
    rt = (Path(__import__("vow").__file__).parent / "runtime.py").read_text()
    out = tmp_path / "app.py"
    out.write_text(generate(c.result, rt))
    res = subprocess.run([sys.executable, "-I", str(out)], capture_output=True, text=True, cwd=tmp_path)
    assert res.stdout.strip() == "42", res.stderr


def test_mutual_recursion_with_decreases_is_allowed_and_checked():
    src = """
fn is_even(n: Int) -> Bool
  requires n >= 0
  decreases n
  ensures result == (n % 2 == 0)
{
  if n == 0 { true } else { is_odd(n - 1) }
}
fn is_odd(n: Int) -> Bool
  requires n >= 0
  decreases n
  ensures result == (n % 2 == 1)
{
  if n == 0 { false } else { is_even(n - 1) }
}"""
    c = compile_source(src)
    assert c.ok, [d.human() for d in c.diags]
    mod = load_module(c.python)
    assert mod.is_even(10) and mod.is_odd(7)
    obs = [o for p in prove(c.result) for o in p.obligations]
    assert all(o.status == "proved" for o in obs), [o.to_dict() for o in obs]
    bad = src.replace("decreases n\n  ensures result == (n % 2 == 1)", "ensures result == (n % 2 == 1)")
    assert "V009" in [d.code for d in compile_source(bad).diags]


def test_string_ordering_is_provable():
    src = 'fn first(a: Str, b: Str) -> Str ensures result <= a && result <= b { if a <= b { a } else { b } }'
    obs = [o for p in prove(compile_source(src).result) for o in p.obligations]
    assert obs and all(o.status == "proved" for o in obs)


def test_requires_bounds_guide_generation():
    src = """
fn day_index(m: Int, d: Int) -> Int
  requires 1 <= m && m <= 12
  requires 1 <= d && d <= 28
  ensures result >= 0
{
  (m - 1) * 28 + d - 1
}"""
    c = compile_source(src)
    rep = property_tests(c.result, load_module(c.python))[0]
    assert rep.status == "pass" and rep.valid_inputs >= 150


def test_audit_counts_kills_by_callers():
    src = """
fn helper(x: Int) -> Int
  ensures true
{
  x + 1
}
fn top(x: Int) -> Int
  ensures result == x + 1
{
  helper(x)
}"""
    rep = audit_all(parse(src))[0]
    assert rep.fn == "helper" and rep.to_dict()["survivors"] == []


# ---------------------------------------------------------------- break / continue

LOOPS = """
/// Sum of the non-negative even numbers before the first negative number.
fn sum_evens_until_negative(xs: List[Int]) -> Int
  ensures result >= 0
  example sum_evens_until_negative([2, 3, 4, -1, 6]) == 6
  example sum_evens_until_negative([]) == 0
{
  var total = 0
  var i = 0
  while i < len(xs)
    invariant 0 <= i && i <= len(xs) && total >= 0
    decreases len(xs) - i
  {
    let x = xs[i]
    i += 1
    if x < 0 { break }
    if x % 2 != 0 { continue }
    total += x
  }
  total
}

fn first_index(xs: List[Int], key: Int) -> Int
  ensures -1 <= result && result < len(xs)
  ensures result >= 0 ==> xs[result] == key
{
  var found = -1
  for i in range(0, len(xs))
    invariant -1 <= found && found < len(xs) && (found >= 0 ==> xs[found] == key)
  {
    if xs[i] == key {
      found = i
      break
    }
  }
  found
}
"""


def test_break_and_continue_run_and_prove():
    c = compile_source(LOOPS)
    assert c.ok, [d.human() for d in c.diags]
    mod = load_module(c.python)
    assert mod.sum_evens_until_negative([2, 3, 4, -1, 6]) == 6
    assert mod.first_index([5, 7, 7], 7) == 1 and mod.first_index([1], 9) == -1
    obs = [o for p in prove(c.result) for o in p.obligations]
    bad = [o.to_dict() for o in obs if o.status == "refuted"]
    assert not bad, bad
    loop_obs = [o for o in obs if o.id.startswith("sum_evens_until_negative#") and o.kind in ("loop-inv", "decreases")]
    assert loop_obs and all(o.status == "proved" for o in loop_obs), [o.to_dict() for o in loop_obs]


def test_continue_that_skips_progress_is_caught():
    bad = LOOPS.replace("    let x = xs[i]\n    i += 1\n    if x < 0 { break }\n    if x % 2 != 0 { continue }\n    total += x",
                        "    let x = xs[i]\n    if x < 0 { break }\n    if x % 2 != 0 { continue }\n    total += x\n    i += 1")
    c = compile_source(bad)
    assert c.ok
    obs = [o for p in prove(c.result) for o in p.obligations if o.kind == "decreases"]
    assert any(o.status == "refuted" for o in obs)
    with pytest.raises(AssertionError, match="did not decrease"):
        load_module(c.python).sum_evens_until_negative([1])


def test_break_outside_loop_is_rejected():
    assert "V017" in codes("fn f(x: Int) -> Int ensures result == x { if x > 0 { break }\n x }")
